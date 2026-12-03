"""Audit one local extracted XBRL filing and show the supporting facts."""

import argparse
from collections import Counter
from pathlib import Path

from herculean_audit.calcgraph.walk import run_calculations
from herculean_audit.xbrl.source import load_source, parse_source
from herculean_audit.xbrl.xml import XbrlError


def main() -> None:
    """Print calculation coverage and the evidence for the first five failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filing", required=True, type=Path)
    args = parser.parse_args()
    try:
        filing = parse_source(load_source(args.filing), args.filing.name)
    except (OSError, XbrlError) as exc:
        parser.exit(1, f"{exc}\n")
    checks = run_calculations(filing)
    counts = Counter(check.status for check in checks)
    print(f"{filing.id} | {len(filing.facts)} facts | {len(filing.contexts)} contexts")
    print(f"{counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped")
    issues = list(filing.issues) + [c.reason for c in checks if c.reason]
    for issue in issues[:5]:
        print(f"  Coverage: {issue}")
    for check in [c for c in checks if c.status == "failed"][:5]:
        label = filing.labels.get(check.parent, check.parent.rsplit("}", 1)[-1])
        print(f"  {label} ({check.context_id}, {check.unit_id}, line {check.parent_line})")
        print(f"    Reported {check.reported:,}. Sum {check.expected:,}. Gap {check.difference:,}.")
        print(f"    Rounding tolerance {check.tolerance:,}.")
        for child in check.children:
            print(f"    {child.concept.rsplit('}', 1)[-1]} {child.value:,} × {child.weight}")
    print(f"{len(issues)} coverage notes")


if __name__ == "__main__":
    main()
