"""Measure label recovery on the actual Herculean audit snapshot."""

import csv
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path

from herculean_audit import __version__
from herculean_audit.calcgraph.walk import CalcCheck
from herculean_audit.rules import dimensional
from herculean_audit.rules.disclosure import SHARES, USD
from herculean_audit.rules.engine import AuditReport, audit
from herculean_audit.rules.sign import SignCatalog
from herculean_audit.rules.taxonomy import TAXONOMIES, is_standard
from herculean_audit.xbrl.model import Filing
from herculean_audit.xbrl.source import load_source, parse_source
from herculean_audit.xbrl.xml import XBRLI, XbrlError, xml_root

CALCULATION_CODE = "DQC.US.0126.9590"
SIGN_PREFIX = "DQC.US.0015."
UNIT_MEASURES = {"USD": USD, "shares": SHARES, "pure": f"{XBRLI}pure"}
DATE = r"\d{4}-\d{2}-\d{2}"
PERIOD = re.compile(rf"(?:(?P<start>{DATE}) to )?(?P<end>{DATE})\Z")
SIGN_DETAIL = re.compile(r"\[DQC\.US\.0015\.\d+\][ \t]+(\S+) has a value of (\S+)")
CHILD_SUM = re.compile(r"The sum of these child components is ([+-]?[\d,]+(?:\.\d+)?)\.")
DIMENSIONAL_DETAIL = re.compile(
    r"In the statement (?P<role>[^\r\n]+?) the concept (?P<concept>\S+) with a value of "
    r"(?P<reported>[+-]?[\d,]+(?:\.\d+)?) is not equal to the dimensional breakdown of "
    r"(?P<expected>[+-]?[\d,]+(?:\.\d+)?)"
)
MEMBER_AXES = re.compile(r"-->[ \t]*([\w-]+:[\w-]+Axis)[ \t]*=")
REQUIRED_COLUMNS = {
    "assertion.code",
    "assertion.detail",
    "folder_name",
    "report.accession",
    "report.base-taxonomy",
    "report.sec-url",
}


@dataclass(frozen=True)
class Label:
    """The normalized fields carried by one observed assertion."""

    code: str
    concept: str
    reported: Decimal
    begin: str | None
    end: str
    measure: str
    reference_sum: Decimal | None = None
    statement_role: str | None = None


def _field(detail: str, field: str) -> str | None:
    pattern = rf"^[ \t]*{re.escape(field)}[ \t]*:[ \t]*([^\r\n]*)"
    match = re.search(pattern, detail, re.MULTILINE | re.IGNORECASE)
    return match[1].strip() if match else None


def _amount(text: str) -> Decimal:
    value = Decimal(text.replace(",", ""))
    if not value.is_finite():
        raise ValueError("Expected a finite numeric label")
    return value


def _label(row: dict[str, str], sign: SignCatalog | None) -> tuple[Label | None, str]:
    code, detail = row["assertion.code"], row["assertion.detail"]
    statement_role = None
    reference_text = None
    if code == CALCULATION_CODE:
        concept, number = _field(detail, "Total Element"), _field(detail, "Total Value")
        period, unit = _field(detail, "Total period"), _field(detail, "Unit of Total")
        total = CHILD_SUM.search(detail)
        reference_text = total[1] if total else None
    elif code.startswith(SIGN_PREFIX):
        if sign is None or row["report.base-taxonomy"] != "US GAAP 2023":
            return None, "outside_scope"
        observed = SIGN_DETAIL.search(detail)
        if not observed:
            return None, "invalid_label"
        concept, number = observed.groups()
        if sign.rules.get(concept.rsplit(":", 1)[-1]) != code.removeprefix(SIGN_PREFIX):
            return None, "outside_scope"
        period, unit = _field(detail, "Period"), _field(detail, "Unit")
    elif code == dimensional.RULE_ID:
        if set(MEMBER_AXES.findall(detail)) != {f"us-gaap:{dimensional.AXIS}"}:
            return None, "outside_scope_other_axis"
        observed = DIMENSIONAL_DETAIL.search(detail)
        if not observed:
            return None, "invalid_label"
        concept, number = observed["concept"], observed["reported"]
        statement_role = observed["role"]
        if concept.removeprefix("us-gaap:") not in dimensional.CONCEPTS:
            return None, "outside_scope_other_concept"
        period, unit = _field(detail, "Period"), _field(detail, "Unit")
        if unit != "USD":
            return None, "outside_scope_other_unit"
        reference_text = observed["expected"]
    else:
        return None, "outside_scope"
    dimensions = _field(detail, "Dimensions")
    if dimensions or unit not in UNIT_MEASURES:
        return None, "outside_scope"
    dates = PERIOD.fullmatch(period or "")
    if not dates or dimensions is None or not concept or not number or ":" not in concept:
        return None, "invalid_label"
    try:
        value = _amount(number)
        reference_sum = _amount(reference_text) if reference_text else None
    except (InvalidOperation, ValueError):
        return None, "invalid_label"
    return Label(
        code,
        concept,
        value,
        dates["start"],
        dates["end"],
        UNIT_MEASURES[unit],
        reference_sum,
        statement_role,
    ), ""


def _matching_facts(filing: Filing, label: Label, namespaces: dict) -> set[tuple[str, str, str]]:
    prefix, local = label.concept.rsplit(":", 1)
    exact = f"{{{namespaces[prefix]}}}{local}" if namespaces.get(prefix) else None
    result = set()
    for fact in filing.facts:
        if fact.concept != exact and not (
            prefix in TAXONOMIES and is_standard(fact.concept, prefix, local)
        ):
            continue
        context = filing.contexts.get(fact.context_id)
        unit = filing.units.get(fact.unit_id)
        if (
            fact.value == label.reported
            and context
            and unit
            and not context.dimensions
            and not context.extra
            and context.start == label.begin
            and context.end == label.end
            and unit.key == ((label.measure,), ())
        ):
            result.add((fact.concept, fact.context_id, fact.unit_id))
    return result


def _resolve(
    filing: Filing,
    report: AuditReport,
    label: Label,
    namespaces: dict,
) -> tuple[str, CalcCheck | None]:
    keys = _matching_facts(filing, label, namespaces)
    if not keys:
        return "fact_unmatched", None
    if len({key[0] for key in keys}) != 1:
        return "fact_ambiguous", None
    if label.code.startswith(SIGN_PREFIX):
        recovered = any(
            finding.rule_id == label.code
            and (finding.concept, finding.context_id, finding.unit_id) in keys
            for finding in report.findings
        )
        return ("recovered" if recovered else "not_flagged"), None

    candidates = report.checks
    if label.statement_role:
        role_key = " ".join(label.statement_role.lower().split())
        candidates = tuple(
            check
            for check in report.dimensional_checks
            if " ".join(filing.role_definitions.get(check.role, "").lower().split()) == role_key
        )
    checks = [
        check for check in candidates if (check.parent, check.context_id, check.unit_id) in keys
    ]
    failures = [check for check in checks if check.status == "failed"]
    if failures:
        exact = next((check for check in failures if check.expected == label.reference_sum), None)
        if label.statement_role and exact is None:
            return "different_expected_sum", None
        return "recovered", exact or failures[0]
    if any(check.status == "passed" for check in checks):
        return "not_flagged", None
    return ("calculation_skipped" if checks else "no_matching_calculation"), None


def _example(row: dict[str, str], label: Label, check: CalcCheck) -> dict:
    return {
        "filing": row["folder_name"],
        "source_url": row["report.sec-url"],
        "concept": label.concept,
        "period_start": label.begin,
        "period_end": label.end,
        "unit": label.measure.rsplit("}", 1)[-1],
        "reported": str(check.reported),
        "expected": str(check.expected),
        "difference": str(check.difference),
        "tolerance": str(check.tolerance),
        "role": check.role,
        "line": check.parent_line,
    }


def evaluate_snapshot(path: Path, sign: SignCatalog | None = None) -> dict:
    """Observe recovered label facts without treating unlabelled predictions as errors."""
    raw = path.read_bytes()
    reader = csv.DictReader(raw.decode("utf-8-sig").splitlines(keepends=True))
    if not REQUIRED_COLUMNS <= set(reader.fieldnames or ()):
        raise ValueError("CSV does not use the expected Herculean snapshot schema")
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in reader:
        if not row["folder_name"]:
            raise ValueError("Herculean label is missing its folder name")
        groups[row["folder_name"]].append(row)
    counts: dict[str, Counter] = defaultdict(Counter)
    folders = {p.name: p for p in path.parent.iterdir() if p.is_dir()}
    exact_calculations = 0
    example = None
    dimensional_example = None
    for folder_name, rows in sorted(groups.items()):
        labels = [(row, *_label(row, sign)) for row in rows]
        for row, label, reason in labels:
            family = row["assertion.code"].rsplit(".", 1)[0]
            counts[family]["labels"] += 1
            if label is None:
                counts[family][reason] += 1
                if reason.startswith("outside_scope_"):
                    counts[family]["outside_scope"] += 1
        supported = [(r, label) for r, label, _ in labels if label]
        if not supported:
            continue
        ambiguous = len({row["report.accession"] for row in rows}) != 1
        source_error = "ambiguous_accession" if ambiguous else None
        if not ambiguous:
            try:
                source = load_source(folders[folder_name])
                filing = parse_source(source, folder_name)
                report = audit(filing, sign)
                namespaces = xml_root(source.instance).nsmap
            except (KeyError, OSError, XbrlError):
                source_error = "source_unavailable"
        for row, label in supported:
            family = label.code.rsplit(".", 1)[0]
            counts[family]["in_scope"] += 1
            outcome, check = (
                (source_error, None)
                if source_error
                else _resolve(filing, report, label, namespaces)
            )
            counts[family][outcome] += 1
            if check and check.expected == label.reference_sum:
                if label.code == dimensional.RULE_ID:
                    counts[family]["expected_sum_matches"] += 1
                    if dimensional_example is None:
                        dimensional_example = _example(row, label, check)
                else:
                    exact_calculations += 1
                    if example is None:
                        example = _example(row, label, check)
    return {
        "kind": "herculean_snapshot_label_recovery",
        "engine_version": __version__,
        "label_sha256": sha256(raw).hexdigest(),
        "filing_folders": len(folders),
        "labelled_folders": len(groups),
        "label_rows": sum(len(rows) for rows in groups.values()),
        "family_results": {key: dict(counts[key]) for key in sorted(counts)},
        "calculation_expected_sum_matches": exact_calculations,
        "calculation_example": example,
        "dimensional_example": dimensional_example,
    }
