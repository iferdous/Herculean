"""Measure what the audit engine recovers from the pinned Herculean label file."""

import argparse
import json
from pathlib import Path

from herculean_audit.eval.snapshot import evaluate_snapshot
from herculean_audit.rules.sign import configured_sign_catalog


def main() -> None:
    """Write aggregate coverage and a matching calculation example when available."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv",
        type=Path,
        nargs="?",
        default=Path("data/herculean/auditing_env/XBRL/mathematical_reasoning.csv"),
    )
    parser.add_argument("--output", type=Path, default=Path("data/eval/latest.json"))
    args = parser.parse_args()
    results = evaluate_snapshot(args.csv, configured_sign_catalog())
    payload = json.dumps(results, indent=2) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
