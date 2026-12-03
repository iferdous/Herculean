from dataclasses import replace

import duckdb
import pytest

from herculean_audit.store.database import AuditStore
from herculean_audit.store.model import FilingConflict, FilingMetadata


def test_idempotent_registration_and_persistent_cache(tmp_path, balance_source):
    path = tmp_path / "audit.duckdb"
    store = AuditStore(path)
    filing = FilingMetadata("example", accession="0000000001-23-000001")
    assert store.register(balance_source, filing)
    assert not store.register(balance_source, filing)
    first = store.run(filing.filing_id)
    assert not first["cached"]
    store.close()

    store = AuditStore(path)
    second = store.run(balance_source.fingerprint)
    assert second["cached"]
    assert first["findings"] == second["findings"]
    assert first["run_id"] != second["run_id"]
    assert store.run_record(first["run_id"])["findings_count"] == 1
    assert store.counts() == {
        "filings": 1,
        "facts": 3,
        "audit_results": 1,
        "audit_runs": 2,
        "ingest_log": 0,
    }
    store.close()


def test_bulk_fact_batches_keep_precision_ordinals_and_nulls(tmp_path, balance_source, monkeypatch):
    from herculean_audit.store import database

    monkeypatch.setattr(database, "FACT_BATCH_SIZE", 2)
    path = tmp_path / "audit.duckdb"
    exact = b"12345678901234567890.012345678901"
    instance = balance_source.instance.replace(b"1234000", exact).replace(
        b"</xbrli:xbrl>", b'<d:Note contextRef="current">Original note</d:Note></xbrli:xbrl>'
    )
    store = AuditStore(path)
    try:
        assert store.register(replace(balance_source, instance=instance), FilingMetadata("bulk"))
    finally:
        store.close()

    with duckdb.connect(str(path), read_only=True) as connection:
        rows = connection.execute(
            "SELECT ordinal, value_decimal, value_text, fact_id, context_json IS NOT NULL, "
            "unit_json IS NOT NULL FROM facts WHERE filing_id = 'bulk' ORDER BY ordinal"
        ).fetchall()
    assert [row[0] for row in rows] == [0, 1, 2, 3]
    assert rows[0] == (0, exact.decode(), exact.decode(), "f-assets", True, True)
    assert rows[-1] == (3, None, "Original note", None, True, False)


def test_original_and_amendment_are_distinct(tmp_path, balance_source):
    store = AuditStore(tmp_path / "audit.duckdb")
    original = FilingMetadata("original", accession="0000000001-23-000001", form="10-K")
    amendment = FilingMetadata("amendment", accession="0000000001-23-000002", form="10-K/A")
    revised = replace(
        balance_source, instance=balance_source.instance.replace(b"1234000", b"1230000")
    )
    assert store.register(balance_source, original)
    assert store.register(revised, amendment)
    assert store.run("original")["summary"]["failed"] == 1
    assert store.run("amendment")["summary"]["passed"] == 1
    with pytest.raises(FilingConflict):
        store.register(revised, original)
    assert len(store.filings(20, 0)) == 2
    store.close()


def test_different_linkbase_produces_different_audit_result(tmp_path, balance_source):
    store = AuditStore(tmp_path / "audit.duckdb")
    source_without_linkbase = replace(balance_source, linkbases={})
    assert store.register(balance_source, FilingMetadata("with"))
    assert store.register(source_without_linkbase, FilingMetadata("without"))
    assert store.run("with")["findings"]
    assert not store.run("without")["findings"]
    assert store.run("without")["issues"] == ["No calculation linkbase supplied"]
    store.close()


def test_same_filing_id_cannot_hide_an_accession_change(tmp_path, balance_source):
    store = AuditStore(tmp_path / "audit.duckdb")
    filed = FilingMetadata("known", accession="0000000001-23-000001")
    store.register(balance_source, filed)
    with pytest.raises(FilingConflict):
        store.register(balance_source, replace(filed, accession="0000000001-23-000002"))
    assert store.filing("known")["accession"] == filed.accession
    store.close()


def test_failed_computation_records_attempt_without_caching(tmp_path, balance_source, monkeypatch):
    from herculean_audit.store import database

    store = AuditStore(tmp_path / "audit.duckdb")
    store.register(balance_source, FilingMetadata("example"))
    original = database.audit

    def fail(*_):
        raise RuntimeError("Simulated computation failure")

    monkeypatch.setattr(database, "audit", fail)
    with pytest.raises(RuntimeError):
        store.run("example")
    assert store.counts()["audit_runs"] == 1
    assert store.counts()["audit_results"] == 0
    assert store.filings(1, 0)[0]["findings_count"] is None
    monkeypatch.setattr(database, "audit", original)
    assert not store.run("example")["cached"]
    assert store.counts()["audit_runs"] == 2
    store.close()
