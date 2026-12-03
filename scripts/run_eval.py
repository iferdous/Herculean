"""Evaluate a local benchmark using its verified rule, filing, and concept columns."""

import argparse
import json
from pathlib import Path

from herculean_audit.eval.corpus import Labels, run_corpus
from herculean_audit.xbrl.xml import XbrlError


def main() -> None:
    """Print an evaluation summary and persist reproducible counts as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--rule-column", required=True)
    parser.add_argument("--filing-column", required=True)
    parser.add_argument("--concept-column", required=True)
    parser.add_argument("--context-column")
    parser.add_argument("--concept-format", choices=("local", "expanded"), required=True)
    parser.add_argument("--output", type=Path, default=Path("data/eval/latest.json"))
    args = parser.parse_args()
    columns = Labels(
        args.rule_column,
        args.filing_column,
        args.concept_column,
        args.context_column,
        args.concept_format,
    )
    try:
        result = run_corpus(args.csv, columns)
    except (OSError, ValueError, XbrlError) as exc:
        parser.exit(1, f"{exc}\n")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["all_labelled_rules"]["overall"], indent=2))


if __name__ == "__main__":
    main()
