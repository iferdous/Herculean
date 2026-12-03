"""Single-process DuckDB ownership with transactional loading and audit history."""

import json
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path
from threading import RLock
from time import perf_counter
from uuid import uuid4

import duckdb

from herculean_audit import __version__
from herculean_audit.rules.engine import audit, rule_versions
from herculean_audit.rules.sign import configured_sign_catalog
from herculean_audit.xbrl.excerpts import excerpt
from herculean_audit.xbrl.source import Source, parse_source

from .model import FilingConflict, FilingMetadata, MissingFiling

FACT_BATCH_SIZE = 4096


class AuditStore:
    """Own one DuckDB writer and serialize operations on its shared connection."""

    def __init__(self, path: str | Path):
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        self.sign_catalog = configured_sign_catalog()
        self.rule_versions = rule_versions(self.sign_catalog)
        self._db = duckdb.connect(str(path))
        self._lock = RLock()
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS migrations("
            "name VARCHAR PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT now())"
        )
        applied = {r[0] for r in self._db.execute("SELECT name FROM migrations").fetchall()}
        for migration in sorted(
            files(__package__).joinpath("migrations").iterdir(), key=lambda p: p.name
        ):
            if migration.name.endswith(".sql") and migration.name not in applied:
                with self._transaction() as db:
                    db.execute(migration.read_text(encoding="utf-8"))
                    db.execute("INSERT INTO migrations(name) VALUES (?)", [migration.name])

    def close(self) -> None:
        """Release the database connection on application shutdown."""
        with self._lock:
            self._db.close()

    @contextmanager
    def _transaction(self):
        with self._lock:
            self._db.execute("BEGIN TRANSACTION")
            try:
                yield self._db
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise

    def register(self, source: Source, metadata: FilingMetadata) -> bool:
        """Load source bytes and facts atomically. Return false for an identical ingest."""
        fingerprint = source.fingerprint
        with self._lock:
            if self._already_registered(metadata, fingerprint):
                return False
        filing = parse_source(source, metadata.filing_id)
        documents = [
            (fingerprint, "instance", "", source.instance),
            *((fingerprint, "schema", n, c) for n, c in source.schemas.items()),
            *((fingerprint, "linkbase", n, c) for n, c in source.linkbases.items()),
        ]
        contexts = {key: json.dumps(asdict(value)) for key, value in filing.contexts.items()}
        units = {key: json.dumps(asdict(value)) for key, value in filing.units.items()}
        with self._transaction() as db:
            if self._already_registered(metadata, fingerprint):
                return False
            db.execute(
                """
                INSERT INTO filings(
                    filing_id, accession, ticker, cik, form, period_end, filed_date,
                    source_url, kind, fingerprint, instance_hash, parser_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [*asdict(metadata).values(), fingerprint, source.instance_hash, __version__],
            )
            db.executemany(
                "INSERT INTO source_documents VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
                documents,
            )
            for start in range(0, len(filing.facts), FACT_BATCH_SIZE):
                batch = filing.facts[start : start + FACT_BATCH_SIZE]
                rows = [
                    {
                        "ordinal": index,
                        "concept": fact.concept,
                        "context_id": fact.context_id,
                        "context_json": contexts.get(fact.context_id),
                        "unit_json": units.get(fact.unit_id),
                        "fact_id": fact.id,
                        "source_line": fact.line,
                        "decimals": str(fact.decimals) if fact.decimals is not None else None,
                        "value_decimal": str(fact.value) if fact.value is not None else None,
                        "value_text": fact.raw_value,
                        "is_nil": fact.nil,
                    }
                    for index, fact in enumerate(batch, start)
                ]
                db.execute(
                    "INSERT INTO facts BY NAME SELECT ? AS filing_id, unnest(?, recursive := true)",
                    [metadata.filing_id, rows],
                )
        return True

    def _already_registered(self, metadata: FilingMetadata, fingerprint: str) -> bool:
        row = self._db.execute(
            "SELECT filing_id, accession, fingerprint FROM filings "
            "WHERE filing_id = ? OR accession = ?",
            [metadata.filing_id, metadata.accession],
        ).fetchall()
        if not row:
            return False
        if row != [(metadata.filing_id, metadata.accession, fingerprint)]:
            raise FilingConflict(f"Identity {metadata.filing_id!r} is already in use")
        return True

    def _select_records(self, sql: str, parameters: list) -> list[dict]:
        with self._lock:
            rows = self._db.execute(sql, parameters)
            columns = [column[0] for column in rows.description]
            return [dict(zip(columns, row, strict=True)) for row in rows.fetchall()]

    def filings(self, limit: int, offset: int) -> list[dict]:
        """Return stable, paginated filing metadata with the latest finding count."""
        return self._select_records(
            """
            SELECT f.*, (
                SELECT findings_count FROM audit_runs r WHERE r.filing_id = f.filing_id
                AND r.status = 'completed'
                ORDER BY r.finished_at DESC, r.run_id DESC LIMIT 1
            ) AS findings_count
            FROM filings f ORDER BY filing_id LIMIT ? OFFSET ?
            """,
            [limit, offset],
        )

    def filing(self, identity: str) -> dict:
        """Resolve a unique filing identity or exact bundle fingerprint."""
        rows = self._select_records("SELECT * FROM filings WHERE filing_id = ?", [identity])
        if not rows:
            rows = self._select_records(
                "SELECT * FROM filings WHERE fingerprint = ? LIMIT 2", [identity]
            )
        if not rows:
            raise MissingFiling(identity)
        if len(rows) > 1:
            raise FilingConflict("Several filing IDs refer to this bundle; use the filing ID")
        return rows[0]

    def source_excerpt(self, identity: str, line: int) -> list[dict]:
        """Return a bounded excerpt from the original extracted instance."""
        filing = self.filing(identity)
        with self._lock:
            (content,) = self._db.execute(
                "SELECT content FROM source_documents WHERE fingerprint = ? AND kind = 'instance'",
                [filing["fingerprint"]],
            ).fetchone()
        return excerpt(content, line)

    def _source(self, fingerprint: str) -> Source:
        rows = self._select_records(
            "SELECT kind, name, content FROM source_documents WHERE fingerprint = ?",
            [fingerprint],
        )
        by_kind = {(r["kind"], r["name"]): r["content"] for r in rows}
        return Source(
            by_kind["instance", ""],
            {name: raw for (kind, name), raw in by_kind.items() if kind == "schema"},
            {name: raw for (kind, name), raw in by_kind.items() if kind == "linkbase"},
        )

    def run(self, identity: str) -> dict:
        """Replay or reuse a versioned result and append an audit event."""
        start, tick = datetime.now(UTC), perf_counter()
        run_id = uuid4().hex
        filing = self.filing(identity)
        filing_id, fingerprint = filing["filing_id"], filing["fingerprint"]
        rule_key = json.dumps(self.rule_versions, sort_keys=True, separators=(",", ":"))
        key = [filing_id, fingerprint, __version__, rule_key]
        query = """
            SELECT report FROM audit_results
            WHERE filing_id = ? AND fingerprint = ? AND engine_version = ? AND rule_key = ?
        """
        with self._lock:
            row = self._db.execute(query, key).fetchone()
        fresh = None
        if row is None:
            try:
                parsed = parse_source(self._source(fingerprint), filing_id)
                fresh = audit(parsed, self.sign_catalog).to_dict()
            except Exception:
                with self._transaction() as db:
                    db.execute(
                        """
                        INSERT INTO audit_runs (
                            run_id, filing_id, fingerprint, engine_version, rule_key, started_at,
                            cached, findings_count, elapsed_ms, status, error_code
                        ) VALUES (?, ?, ?, ?, ?, ?, false, 0, ?, 'failed', 'AUDIT_FAILED')
                        """,
                        [run_id, *key, start, (perf_counter() - tick) * 1000],
                    )
                raise
        with self._transaction() as db:
            row = db.execute(query, key).fetchone()
            cached = row is not None
            report = json.loads(row[0]) if cached else fresh
            if not cached:
                db.execute(
                    "INSERT INTO audit_results"
                    "(filing_id, fingerprint, engine_version, rule_key, report) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [*key, json.dumps(report)],
                )
            elapsed = (perf_counter() - tick) * 1000
            db.execute(
                """
                INSERT INTO audit_runs (
                    run_id, filing_id, fingerprint, engine_version, rule_key, started_at,
                    cached, findings_count, elapsed_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [run_id, *key, start, cached, len(report["findings"]), elapsed],
            )
        return {
            **report,
            "run_id": run_id,
            "filing_hash": fingerprint,
            "cached": cached,
            "engine_version": __version__,
            "rule_versions": self.rule_versions,
            "latency_ms": elapsed,
            "deterministic_cost_usd": "0",
            "source_kind": filing["kind"],
            "source_url": filing["source_url"],
        }

    def latest_report(self, identity: str) -> dict | None:
        """Read the newest persisted report without creating an audit event."""
        filing = self.filing(identity)
        rows = self._select_records(
            "SELECT report FROM audit_results WHERE filing_id = ? ORDER BY created_at DESC LIMIT 1",
            [filing["filing_id"]],
        )
        return json.loads(rows[0]["report"]) if rows else None

    def run_record(self, run_id: str) -> dict:
        """Return one historical audit event without replaying the filing."""
        rows = self._select_records("SELECT * FROM audit_runs WHERE run_id = ?", [run_id])
        if not rows:
            raise MissingFiling(run_id)
        return rows[0]

    def log_ingest(self, url: str, status: int | None, size: int, error: str | None) -> None:
        """Save one upstream request outcome for auditability."""
        with self._lock:
            self._db.execute(
                "INSERT INTO ingest_log(url, status_code, bytes, error) VALUES (?, ?, ?, ?)",
                [url, status, size, error],
            )

    def counts(self) -> dict[str, int]:
        """Return row counts for small, predefined health checks."""
        with self._lock:
            return {
                table: self._db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                for table in ("filings", "facts", "audit_results", "audit_runs", "ingest_log")
            }
