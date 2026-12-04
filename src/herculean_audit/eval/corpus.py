"""Legacy generic scorer for complete truth sets.

The canonical Herculean label replay and public benchmark use snapshot.py.
See docs/benchmark-replay.md for the measured scope and reproduction steps.
"""

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from herculean_audit import __version__
from herculean_audit.rules.engine import RULE_VERSIONS, audit, rule_versions
from herculean_audit.rules.sign import configured_sign_catalog
from herculean_audit.rules.taxonomy import local_name
from herculean_audit.xbrl.source import load_source, parse_source

from .matcher import AssertionKey, evaluate


@dataclass(frozen=True)
class Labels:
    """File schema and normalized keys for the selected audit scope."""

    rule: str
    filing: str
    concept: str
    context: str | None
    concept_format: str


def run_corpus(csv_path: Path, columns: Labels) -> dict:
    """Audit every local filing folder and score the rules represented in the CSV."""
    labels: Counter[AssertionKey] = Counter()
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        requested = {columns.rule, columns.filing, columns.concept}
        if columns.context:
            requested.add(columns.context)
        if not requested <= set(reader.fieldnames or []):
            raise ValueError(f"Required columns {sorted(requested)} not in {reader.fieldnames}")
        for row in reader:
            if any(not row.get(col) for col in requested):
                raise ValueError(f"Missing assertion key field at CSV line {reader.line_num}")
            labels[
                AssertionKey(
                    row[columns.rule],
                    row[columns.filing],
                    row[columns.concept],
                    row[columns.context] if columns.context else "",
                )
            ] += 1
    if not labels:
        raise ValueError("Cannot evaluate an empty label file")
    folders = {
        p.name: p
        for p in csv_path.parent.iterdir()
        if p.is_dir() and p.name.lower().startswith(("10k-", "10q-", "10-k-", "10-q-"))
    }
    unrecognized = {k.filing for k in labels} - folders.keys()
    if unrecognized:
        raise ValueError(f"Filing labels must match local folder names: {sorted(unrecognized)[:5]}")
    labelled_rules = {k.rule for k in labels}
    sign_catalog = configured_sign_catalog()
    known_rules = set(RULE_VERSIONS)
    if sign_catalog:
        known_rules.update(f"DQC.US.0015.{suffix}" for suffix in sign_catalog.rules.values())
    supported_rules = labelled_rules & known_rules
    if not supported_rules:
        raise ValueError("No exact rule IDs overlap. Inspect assertion identifiers before scoring.")
    predictions: Counter[AssertionKey] = Counter()
    for name, folder in sorted(folders.items()):
        report = audit(parse_source(load_source(folder), name), sign_catalog)
        for finding in report.findings:
            if finding.rule_id in supported_rules:
                predictions[
                    AssertionKey(
                        finding.rule_id,
                        name,
                        local_name(finding.concept)
                        if columns.concept_format == "local"
                        else finding.concept,
                        finding.context_id if columns.context else "",
                    )
                ] += 1
    unlabeled = folders.keys() - {k.filing for k in labels}
    flagged_unlabeled = {k.filing for k in predictions} & unlabeled
    return {
        "scope": "agreement with observed assertions",
        "engine_version": __version__,
        "rule_versions": rule_versions(sign_catalog),
        "filings": len(folders),
        "unsupported_labelled_rules": sorted(labelled_rules - supported_rules),
        "unlabelled_filings": len(unlabeled),
        "unlabelled_filings_flagged": len(flagged_unlabeled),
        "unlabelled_filing_flag_rate": len(flagged_unlabeled) / len(unlabeled)
        if unlabeled
        else None,
        "all_labelled_rules": evaluate(labels, predictions),
        "implemented_rules": evaluate(
            Counter({k: n for k, n in labels.items() if k.rule in supported_rules}), predictions
        ),
    }
