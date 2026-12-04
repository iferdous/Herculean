"""Count the first blocker for every calculation and sample failures for manual review."""

import argparse
import json
from collections import Counter
from pathlib import Path
from random import Random

from herculean_audit.calcgraph.walk import CalcCheck, numeric_groups, run_calculations
from herculean_audit.eval.calculation_coverage import classify_skip
from herculean_audit.xbrl.model import Filing
from herculean_audit.xbrl.source import load_source, parse_source

SAMPLE_SEED = 20261203
SAMPLE_SIZE = 20


def _evidence(filing: Filing, check: CalcCheck) -> dict:
    context = filing.contexts[check.context_id]
    return {
        "filing": filing.id,
        "rule": "CALC_SUM",
        "concept": check.parent,
        "role": check.role,
        "arcrole": check.arcrole,
        "context": check.context_id,
        "period_start": context.start,
        "period_end": context.end,
        "dimensions": context.dimensions,
        "unit": check.unit_id,
        "parent_line": check.parent_line,
        "reported": str(check.reported),
        "expected": str(check.expected),
        "tolerance": str(check.tolerance),
        "children": [
            {
                "concept": child.concept,
                "value": str(child.value),
                "weight": str(child.weight),
                "line": child.line,
            }
            for child in check.children
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/eval/calculation-coverage.json"))
    args = parser.parse_args()
    folders = sorted(path for path in args.directory.iterdir() if path.is_dir())
    statuses = Counter()
    skip_codes = Counter()
    other_reasons = Counter()
    failures = []
    for folder in folders:
        filing = parse_source(load_source(folder), folder.name)
        groups = numeric_groups(filing)
        for check in run_calculations(filing):
            statuses[check.status] += 1
            if check.status == "skipped":
                code = classify_skip(filing, check, groups)
                skip_codes[code] += 1
                if code == "other":
                    other_reasons[check.reason] += 1
            elif check.status == "failed":
                failures.append(_evidence(filing, check))

    failures.sort(
        key=lambda item: (
            item["filing"],
            item["role"],
            item["arcrole"],
            item["concept"],
            item["context"],
            item["unit"],
            item["parent_line"],
        )
    )
    report = {
        "sample_seed": SAMPLE_SEED,
        "filing_folders": len(folders),
        "calculation_checks": {key: statuses[key] for key in ("passed", "failed", "skipped")},
        "skip_reasons": {
            reason: {"count": count, "percent": round(100 * count / statuses["skipped"], 2)}
            for reason, count in skip_codes.most_common()
        },
        "other_reasons": dict(other_reasons.most_common()),
        "failure_sample": Random(SAMPLE_SEED).sample(failures, min(SAMPLE_SIZE, len(failures))),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(report["calculation_checks"])
    print(report["skip_reasons"])
    print(f"Unique skip descriptions preserved for other: {len(other_reasons)}")
    print(f"Selected {len(report['failure_sample'])} failures with seed {SAMPLE_SEED}")


if __name__ == "__main__":
    main()
