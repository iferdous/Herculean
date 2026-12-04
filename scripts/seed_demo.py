"""Seed a synthetic audit and optionally fetch the original public SEC cases."""

import argparse
import json
import os
from pathlib import Path

import httpx

from herculean_audit.explainer.explain import explain
from herculean_audit.ingest.edgar import EdgarClient
from herculean_audit.rules.disclosure import USD
from herculean_audit.rules.taxonomy import is_standard
from herculean_audit.store.database import AuditStore
from herculean_audit.store.model import FilingMetadata
from herculean_audit.xbrl.model import Filing
from herculean_audit.xbrl.source import load_source, parse_source

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_EXAMPLES = (
    ("320193", "2023-09-30", "0000320193-23-000106"),
    ("789019", "2023-06-30", "0000950170-23-035122"),
)
BALANCE_CONCEPTS = ("Assets", "LiabilitiesAndStockholdersEquity")


def _public_snapshot(report: dict, filing: Filing, metadata: FilingMetadata) -> dict:
    """Keep two original year-end calculation records in the public case."""
    selected = []
    for name in BALANCE_CONCEPTS:
        matching = [
            check
            for check in report["checks"]
            if is_standard(check["parent"], "us-gaap", name)
            and filing.units[check["unit_id"]].key == ((USD,), ())
            and (context := filing.contexts[check["context_id"]]).period_type == "instant"
            and context.end == metadata.period_end
            and context.entity.lstrip("0") == metadata.cik.lstrip("0")
            and not context.dimensions
            and not context.extra
        ]
        if len(matching) != 1:
            raise ValueError(f"Expected one year-end {name} check for {metadata.accession}")
        selected.append(matching[0])
    return explain(
        {
            **report,
            "source_kind": "edgar-balance",
            "accession": metadata.accession,
            "summary": {
                status: sum(check["status"] == status for check in selected)
                for status in ("passed", "failed", "skipped")
            },
            "checks": selected,
            "reporting_periods": {check["context_id"]: metadata.period_end for check in selected},
            "findings": [
                finding
                for finding in report["findings"]
                if any(
                    (finding["concept"], finding["line"], finding["role"])
                    == (check["parent"], check["parent_line"], check["role"])
                    for check in selected
                )
            ],
            "issues": [],
        }
    )


def main() -> None:
    """Include original SEC bundles only when explicitly requested."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("data/audit.duckdb"))
    parser.add_argument(
        "--edgar", action="store_true", help="Fetch the original Apple and Microsoft 10-Ks"
    )
    parser.add_argument(
        "--snapshot", type=Path, help="Write the three public demo cases, including EDGAR"
    )
    args = parser.parse_args()
    if args.edgar or args.snapshot:
        user_agent = os.getenv("HERCULEAN_SEC_USER_AGENT", "")
        if not user_agent:
            parser.error("Set HERCULEAN_SEC_USER_AGENT to your project name and contact email.")
    base = load_source(ROOT / "tests" / "fixtures" / "synthetic" / "balance")
    store = AuditStore(args.database)
    snapshots = {}
    try:
        sample = FilingMetadata("sample-mismatch", ticker="DEMO", kind="synthetic")
        store.register(base, sample)
        snapshots[sample.filing_id] = explain(store.run(sample.filing_id))
        if args.edgar or args.snapshot:
            with httpx.Client(timeout=20) as transport:
                edgar = EdgarClient(user_agent, transport, log=store.log_ingest)
                for cik, period, accession in PUBLIC_EXAMPLES:
                    source, metadata = edgar.fetch_filing(cik, "10-K", period)
                    if metadata.accession != accession:
                        raise ValueError(
                            f"Expected accession {accession}, found {metadata.accession}"
                        )
                    store.register(source, metadata)
                    report = store.run(metadata.filing_id)
                    snapshots[metadata.filing_id] = _public_snapshot(
                        report, parse_source(source, metadata.filing_id), metadata
                    )
    finally:
        store.close()
    for identity, report in snapshots.items():
        print(f"{identity}: {report['facts_count']} facts, selected checks {report['summary']}")
        for volatile in ("run_id", "cached", "latency_ms"):
            report.pop(volatile)
    if args.snapshot:
        args.snapshot.parent.mkdir(parents=True, exist_ok=True)
        args.snapshot.write_text(json.dumps(snapshots, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
