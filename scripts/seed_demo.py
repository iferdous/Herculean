"""Load one synthetic mismatch and two disclosed SEC balance-sheet replays."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

from herculean_audit.explainer.explain import explain
from herculean_audit.store.database import AuditStore
from herculean_audit.store.model import FilingMetadata
from herculean_audit.xbrl.source import load_source

ROOT = Path(__file__).resolve().parents[1]

PUBLIC_EXAMPLES = (
    (
        "AAPL",
        "0000320193",
        "2023-09-30",
        "352583",
        "290437",
        "62146",
        "https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm",
    ),
    (
        "MSFT",
        "0000789019",
        "2023-06-30",
        "411976",
        "205753",
        "206223",
        "https://www.sec.gov/Archives/edgar/data/789019/000095017023035122/msft-20230630.htm",
    ),
)


def main() -> None:
    """Seed and audit source-labelled examples without downloading any filings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("data/audit.duckdb"))
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    base = load_source(ROOT / "tests" / "fixtures" / "synthetic" / "balance")
    store = AuditStore(args.database)
    snapshots = {}
    try:
        sample = FilingMetadata("sample-mismatch", ticker="DEMO", kind="synthetic")
        store.register(base, sample)
        snapshots[sample.filing_id] = explain(store.run(sample.filing_id))
        for ticker, cik, period, assets, liabilities, equity, url in PUBLIC_EXAMPLES:
            changed = base.instance.decode()
            for old, new in (
                ("DemoIssuer", cik),
                ("2023-09-30", period),
                ('decimals="-3"', 'decimals="-6"'),
                ("1234000</", f"{assets}000000</"),
                ("800000</", f"{liabilities}000000</"),
                ("430000</", f"{equity}000000</"),
            ):
                changed = changed.replace(old, new)
            metadata = FilingMetadata(
                f"replay-{ticker.lower()}-2023",
                ticker=ticker,
                cik=cik,
                form="10-K",
                period_end=period,
                source_url=url,
                kind="public-replay",
            )
            store.register(replace(base, instance=changed.encode()), metadata)
            snapshots[metadata.filing_id] = explain(store.run(metadata.filing_id))
    finally:
        store.close()
    for identity, report in snapshots.items():
        print(f"{identity}: {report['summary']}")
        for volatile in ("run_id", "cached", "latency_ms"):
            report.pop(volatile)
    if args.snapshot:
        args.snapshot.parent.mkdir(parents=True, exist_ok=True)
        args.snapshot.write_text(json.dumps(snapshots, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
