"""Audit a batch of local filings and preserve the evidence needed for triage."""

from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from herculean_audit import __version__
from herculean_audit.rules.engine import audit, rule_versions
from herculean_audit.rules.sign import SignCatalog
from herculean_audit.xbrl.source import load_source, parse_source
from herculean_audit.xbrl.xml import XbrlError


def _audit_folder(folder: Path, catalog: SignCatalog | None) -> dict:
    result = {"folder": str(folder), "filing_id": folder.name}
    try:
        source = load_source(folder)
        report = audit(parse_source(source, folder.name), catalog).to_dict()
    except (OSError, XbrlError) as exc:
        return {**result, "status": "invalid", "error": str(exc)}

    summary = report["summary"]
    if report["findings"]:
        status = "review"
    elif not summary["passed"] or summary["skipped"] or report["issues"]:
        status = "inconclusive"
    else:
        status = "clear"

    return {
        **result,
        "status": status,
        "filing_hash": source.fingerprint,
        "fact_count": report["facts_count"],
        "summary": summary,
        "findings": report["findings"],
        "issues": report["issues"],
        "calculation_exceptions": [
            check for check in report["checks"] if check["status"] != "passed"
        ],
    }


def build_review_queue(folders: Iterable[Path], catalog: SignCatalog | None = None) -> dict:
    """Return a traceable decision for every folder, including failed loads."""
    filings = [_audit_folder(folder, catalog) for folder in folders]
    if not filings:
        raise ValueError("At least one filing folder is required")
    counts = Counter(record["status"] for record in filings)
    return {
        "review_schema": "1",
        "engine_version": __version__,
        "rule_versions": rule_versions(catalog),
        "counts": {
            status: counts[status] for status in ("clear", "review", "inconclusive", "invalid")
        },
        "filings": filings,
    }
