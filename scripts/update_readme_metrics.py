"""Generate the README results from the saved measurement receipts."""

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- measurement-table:start -->"
END = "<!-- measurement-table:end -->"


def _read(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _table() -> str:
    parse = _read("docs/measurements/herculean-parser-m3.json")
    oracle = _read("docs/measurements/arelle-corpus.json")
    benchmark = _read("frontend/src/benchmark-data.json")
    labels = benchmark["family_results"]["DQC.US.0126"]
    exact_sums = benchmark["calculation_expected_sum_matches"]
    cases = _read("frontend/src/use-cases.json")
    outcomes = Counter(item["status"] for case in cases for item in case["observations"])
    controls = _read("docs/measurements/sec-balance-controls.json")
    latency = _read("docs/measurements/representative-api-m3.json")
    largest = max(latency["profiles"], key=lambda profile: profile["facts"])
    before = largest["before"]["cold_upload"]["p50_ms"] / 1000
    after = largest["after"]["cold_upload"]["p50_ms"] / 1000
    queue = parse["review_queue"]
    sample_count = latency["requests_per_path_per_filing"]
    rows = (
        (
            "Public disclosure replays",
            f"**{outcomes['review']} discrepancies detected, "
            f"{outcomes['matched']} controls matched**",
            "Source-backed reconstructions for RTB unit, SEC example scale, and Apple period.",
        ),
        (
            "Original SEC filings",
            f"**{parse['parsed']} of {parse['filing_folders']} folders parsed**, "
            f"{parse['facts']:,} facts",
            f"The pinned snapshot includes {parse['legacy_xml_instances']} legacy XML instances.",
        ),
        (
            "Independent fact comparison",
            f"**{oracle['matched']:,} records matched Arelle**",
            f"Exact tagged fact records across {oracle['exact_match_filings']} filing folders.",
        ),
        (
            "DQC label recovery",
            f"**{exact_sums} of {labels['labels']} calculation labels** "
            "reproduced the same child sum",
            f"{labels['calculation_skipped']} skipped and "
            f"{labels['no_matching_calculation']} lacked a matching calculation.",
        ),
        (
            "Batch review",
            f"**{queue['review']} review, {queue['inconclusive']} inconclusive, "
            f"{queue['invalid']} invalid**",
            "All downloaded folders in a pre-flagged cohort.",
        ),
        (
            "Known-good balance controls",
            f"**{controls['unchanged_passed']} passed, "
            f"{controls['mutations_detected']} paired discrepancies detected**",
            "One consolidated year-end identity per filing, checked against SEC Company Facts.",
        ),
        (
            "Local API timing",
            f"**{before:.2f} s → {after:.2f} s** cold upload p50",
            f"{largest['facts']:,}-fact filing, {sample_count} samples per path and version "
            "on an Apple M3.",
        ),
    )
    lines = ["| Evidence | Measured result | Scope |", "| --- | --- | --- |"]
    lines.extend(f"| {name} | {result} | {scope} |" for name, result, scope in rows)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the committed table is stale")
    args = parser.parse_args()
    readme = ROOT / "README.md"
    current = readme.read_text(encoding="utf-8")
    before, start, remainder = current.partition(START)
    _, end, after = remainder.partition(END)
    if not start or not end:
        parser.error("README measurement table markers are missing")
    generated = f"{before}{START}\n\n{_table()}\n\n{END}{after}"
    if args.check:
        if generated != current:
            parser.exit(1, "Run python scripts/update_readme_metrics.py to refresh the table.\n")
    else:
        readme.write_text(generated, encoding="utf-8")


if __name__ == "__main__":
    main()
