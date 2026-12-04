"""Benchmark the batch review queue on ten fixed non-cohort EDGAR accessions."""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

import duckdb

from herculean_audit.review.batch import build_review_queue
from herculean_audit.rules.sign import configured_sign_catalog

FILINGS = (
    ("320193", "2025-09-27"),  # Apple
    ("789019", "2025-06-30"),  # Microsoft
    ("1652044", "2024-12-31"),  # Alphabet
    ("1045810", "2025-01-26"),  # NVIDIA
    ("909832", "2025-08-31"),  # Costco
    ("104169", "2025-01-31"),  # Walmart
    ("19617", "2024-12-31"),  # JPMorgan Chase
    ("37996", "2024-12-31"),  # Ford
    ("27904", "2024-12-31"),  # Delta Air Lines
    ("1403161", "2025-09-30"),  # Visa
)


def _bundle_folders(database: Path, directory: Path, cohort: set[str]) -> list[dict]:
    with duckdb.connect(str(database), read_only=True) as db:
        rows = db.execute(
            "SELECT accession, ticker, cik, form, period_end, source_url, fingerprint "
            "FROM filings ORDER BY accession"
        ).fetchall()
        records = []
        for accession, ticker, cik, form, period, url, fingerprint in rows:
            if accession in cohort:
                raise ValueError(f"{accession} is in the pinned benchmark cohort")
            folder = directory / accession
            folder.mkdir()
            stem = PurePosixPath(url).stem
            documents = db.execute(
                "SELECT kind, name, content FROM source_documents WHERE fingerprint = ?",
                [fingerprint],
            ).fetchall()
            for kind, name, content in documents:
                if kind == "instance":
                    name = f"{stem}_htm.xml"
                elif kind == "linkbase":
                    name = f"{stem}_{name}.xml"
                (folder / name).write_bytes(content)
            records.append(
                {
                    "accession": accession,
                    "ticker": ticker,
                    "cik": cik,
                    "form": form,
                    "period": period.isoformat(),
                    "source_url": url,
                    "filing_hash": fingerprint,
                }
            )
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--labels",
        type=Path,
        default=Path("data/herculean/auditing_env/XBRL/mathematical_reasoning.csv"),
    )
    parser.add_argument("--output", type=Path, default=Path("data/eval/edgar-queue-sample.json"))
    args = parser.parse_args()
    with args.labels.open(encoding="utf-8-sig", newline="") as labels:
        cohort = {row["report.accession"] for row in csv.DictReader(labels)}
    ingest_script = Path(__file__).with_name("ingest_edgar.py")

    with TemporaryDirectory(prefix="herculean-edgar-") as temporary:
        folder = Path(temporary)
        database = folder / "filings.duckdb"
        for cik, period in FILINGS:
            command = [sys.executable, str(ingest_script), cik, "10-K", period]
            subprocess.run([*command, "--database", str(database)], check=True)
        records = _bundle_folders(database, folder, cohort)
        queue = build_review_queue(
            [folder / record["accession"] for record in records], configured_sign_catalog()
        )

    for record, entry in zip(records, queue["filings"], strict=True):
        if entry.get("filing_hash") != record["filing_hash"]:
            raise ValueError(f"Queue could not replay the exact bundle for {record['accession']}")
        record.update(
            status=entry["status"],
            finding_count=len(entry["findings"]),
            calculation_checks=entry["summary"],
            coverage_issue_count=len(entry["issues"]),
        )
    receipt = {
        "sample_size": len(records),
        "selection": "Fixed annual EDGAR filings outside the pinned Herculean accession list",
        "cohort_accessions_checked": len(cohort),
        "rule_versions": queue["rule_versions"],
        "counts": queue["counts"],
        "filings": records,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Queue counts {queue['counts']}")


if __name__ == "__main__":
    main()
