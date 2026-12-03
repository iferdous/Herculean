"""Generate a counts-only Markdown inventory for an authorized local corpus."""

import argparse
import csv
from pathlib import Path

from herculean_audit.eval.inventory import inventory


def main() -> None:
    """Inspect schema or write an inventory using explicitly selected column names."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv",
        nargs="?",
        type=Path,
        default=Path("data/herculean/auditing_env/XBRL/mathematical_reasoning.csv"),
    )
    parser.add_argument("--rule-column")
    parser.add_argument("--filing-column")
    parser.add_argument("--output", type=Path, default=Path("docs/ground-truth-inventory.md"))
    args = parser.parse_args()
    try:
        if not args.rule_column or not args.filing_column:
            with args.csv.open(encoding="utf-8-sig", newline="") as stream:
                print("CSV columns:", next(csv.reader(stream), []))
            return
        result = inventory(args.csv, args.rule_column, args.filing_column)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    lines = [
        "# Benchmark inventory",
        "",
        f"Rows: {result.rows}",
        f"Columns: {', '.join(result.columns)}",
        f"Distinct rule IDs: {len(result.rules)}",
        f"Distinct filing labels: {len(result.filings)}",
        "",
        "## Rules",
        "",
    ]
    lines.extend(
        f"- {rule}: {count} (example filing: {result.examples[rule]})"
        for rule, count in result.rules.most_common()
    )
    lines += ["", "## Filing counts", ""]
    lines += [f"- {label}: {count}" for label, count in result.filings.most_common()]
    lines += ["", "## Folders with zero assertions", ""]
    if result.zero_assertion_folders is None:
        lines += ["Folder labels could not be reconciled. Absence of labels is unverified."]
        lines += [f"- Unmatched label: {label}" for label in result.unmatched_filing_labels]
    else:
        lines += [f"Count: {len(result.zero_assertion_folders)}", ""]
        lines += [f"- {folder}" for folder in result.zero_assertion_folders]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
