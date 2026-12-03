"""Audit one local extracted XBRL filing and show the supporting facts."""

import argparse
from collections import Counter
from pathlib import Path

from herculean_audit.rules.engine import audit
from herculean_audit.rules.sign import configured_sign_catalog
from herculean_audit.xbrl.source import load_source, parse_source


def main() -> None:
    """Print calculation coverage and the evidence for the first five failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filing", required=True, type=Path)
    parser.add_argument("--rules", action="store_true", help="Print all enabled rule findings")
    args = parser.parse_args()
    try:
        filing = parse_source(load_source(args.filing), args.filing.name)
        report = audit(filing, configured_sign_catalog())
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    checks = report.checks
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
    if args.rules:
        print(f"{len(report.findings)} rule findings")
        for finding in report.findings:
            print(f"  {finding.rule_id} | {finding.label} | {finding.message}")


if __name__ == "__main__":
    main()
