"""Inspect a local benchmark CSV without assuming its gated schema."""

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Inventory:
    """Counts by raw CSV labels, with aggregate folder coverage when resolvable."""

    columns: tuple[str, ...]
    rows: int
    rules: Counter
    filings: Counter
    examples: dict
    zero_assertion_folders: tuple[str, ...] | None
    unmatched_filing_labels: tuple[str, ...]


def inventory(csv_path: Path, rule_column: str, filing_column: str) -> Inventory:
    """Count rows and list zero-assertion folders when all labels map exactly."""
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = tuple(reader.fieldnames or ())
        if not {rule_column, filing_column} <= set(columns):
            raise ValueError(f"Choose rule and filing columns from {list(columns)}")
        rules: Counter = Counter()
        filings: Counter = Counter()
        examples: dict = {}
        for row in reader:
            rule, filing = row[rule_column], row[filing_column]
            if None in row or not rule or not filing or None in row.values():
                raise ValueError(f"Invalid or incomplete row near CSV line {reader.line_num}")
            rules[rule] += 1
            filings[filing] += 1
            examples.setdefault(rule, filing)
    folders = {p.name for p in csv_path.parent.iterdir() if p.is_dir()}
    unmatched = tuple(sorted(filings.keys() - folders))
    zeros = None if unmatched or not folders else tuple(sorted(folders - filings.keys()))
    return Inventory(columns, rules.total(), rules, filings, examples, zeros, unmatched)
