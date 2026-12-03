"""Check a specific extracted XBRL fact against a reviewer-approved disclosure."""

import argparse
import json
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

from herculean_audit.rules.disclosure import SHARES, USD, Disclosure, check_disclosure
from herculean_audit.xbrl.source import Source, parse_source

UNITS = {"USD": USD, "shares": SHARES}


def main() -> None:
    """Return source evidence and a nonzero exit code when review is needed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path)
    parser.add_argument("--fact-id", required=True)
    parser.add_argument("--value", required=True)
    parser.add_argument("--unit", required=True, choices=UNITS)
    parser.add_argument("--instant")
    args = parser.parse_args()
    try:
        expected = Disclosure(Decimal(args.value), UNITS[args.unit], args.instant)
        filing = parse_source(Source(args.instance.read_bytes()), str(args.instance))
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(2, f"{exc}\n")
    result = check_disclosure(filing, args.fact_id, expected)
    print(json.dumps(asdict(result), indent=2))
    if result.status != "matched":
        parser.exit(1)


if __name__ == "__main__":
    main()
