"""Generate the README results from the saved measurement receipts."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- measurement-table:start -->"
END = "<!-- measurement-table:end -->"


def _read(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _table() -> str:
    oracle = _read("docs/measurements/arelle-corpus.json")
    benchmark = _read("frontend/src/benchmark-data.json")
    labels = benchmark["family_results"]["DQC.US.0126"]
    stock_classes = benchmark["family_results"]["DQC.US.0117"]
    exact_sums = benchmark["calculation_expected_sum_matches"]
    controls = _read("docs/measurements/sec-balance-controls.json")
    coverage = _read("docs/measurements/skip-reasons.json")
    edgar = _read("docs/measurements/edgar-queue-sample.json")
    queue = edgar["counts"]
    latency = _read("docs/measurements/representative-api-m3.json")
    largest = max(latency["profiles"], key=lambda profile: profile["facts"])
    before = largest["before"]["cold_upload"]["p50_ms"] / 1000
    after = largest["after"]["cold_upload"]["p50_ms"] / 1000
    sample_count = latency["requests_per_path_per_filing"]
    rows = (
        (
            "Fact extraction",
            f"**{oracle['matched']:,} exact matches**",
            f"Compared duplicate-preserving fact records with Arelle in "
            f"{oracle['exact_match_filings']} filing folders.",
        ),
        (
            "DQC label recovery",
            f"**{exact_sums} of {labels['labels']} calculation labels** "
            "reproduced the same child sum",
            f"{labels['calculation_skipped']} skipped and "
            f"{labels['no_matching_calculation']} lacked a matching calculation.",
        ),
        (
            "Stock-class cross-check",
            f"**{stock_classes['recovered']} of {stock_classes['in_scope']} stock-class labels** "
            "reproduced the same member sum",
            f"{stock_classes['labels']} dimensional labels in the pinned snapshot. "
            "[Preview scope](docs/benchmark-replay.md#what-the-engine-recovered).",
        ),
        (
            "[Calculation coverage](docs/benchmark-replay.md#why-calculations-skip)",
            f"**{coverage['calculation_checks']['skipped']:,} skipped** "
            f"({coverage['skip_percent_of_checks']:.2f}% of checks)",
            "First blocker for each skip, plus a seeded manual review of failed checks.",
        ),
        (
            "Known-good balance controls",
            f"**{controls['unchanged_passed']} passed, "
            f"{controls['mutations_detected']} paired discrepancies detected**",
            "One consolidated year-end identity per filing, checked against SEC Company Facts.",
        ),
        (
            "EDGAR outside the benchmark",
            f"**{queue['clear']} clear, {queue['review']} review, "
            f"{queue['inconclusive']} inconclusive**",
            f"{edgar['sample_size']} fixed 10-Ks. {queue['invalid']} invalid.",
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
