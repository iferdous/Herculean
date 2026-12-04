"""Run approved deterministic checks and assemble a reusable evidence report."""

from collections import Counter
from dataclasses import asdict, dataclass
from decimal import Decimal

from herculean_audit.calcgraph.walk import CalcCheck, run_calculations
from herculean_audit.xbrl.model import Filing

from . import balance, calculations, dates, dimensional
from .model import Finding
from .sign import SignCatalog, sign_findings

RULE_VERSIONS = {
    "CALC_SUM": calculations.VERSION,
    dimensional.RULE_ID: dimensional.VERSION,
    **{rule: balance.VERSION for rule, _, _ in balance.IDENTITIES},
    **{f"DQC.US.0005.{suffix}": dates.VERSION for suffix in ("17", "48", "49")},
}


def rule_versions(sign_catalog: SignCatalog | None = None) -> dict[str, str]:
    """List cache-relevant rule coverage and configuration."""
    if sign_catalog:
        return {**RULE_VERSIONS, "DQC.US.0015": sign_catalog.version}
    return dict(RULE_VERSIONS)


@dataclass(frozen=True)
class AuditReport:
    """A filing's immutable calculation results and deterministic findings."""

    filing_id: str
    facts_count: int
    context_count: int
    unit_count: int
    checks: tuple[CalcCheck, ...]
    findings: tuple[Finding, ...]
    issues: tuple[str, ...]
    dimensional_checks: tuple[CalcCheck, ...] = ()

    def to_dict(self) -> dict:
        """Return the versioned response payload, preserving monetary precision."""
        statuses = Counter(check.status for check in self.checks)
        result = asdict(self)
        del result["dimensional_checks"]
        result["summary"] = {status: statuses[status] for status in ("passed", "failed", "skipped")}
        for item, check in zip(result["checks"], self.checks, strict=True):
            item["tolerance"] = check.tolerance
        return _json_values(result)


def _json_values(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {k: _json_values(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_values(item) for item in value]
    return value


def audit(filing: Filing, sign_catalog: SignCatalog | None = None) -> AuditReport:
    """Run the calculation replay and the supported US-GAAP checks."""
    checks = run_calculations(filing)
    stock_classes = dimensional.dimensional_checks(filing)
    findings = [
        *calculations.calculation_findings(filing, checks),
        *balance.balance_findings(filing),
        *dates.date_findings(filing),
        *dimensional.dimensional_findings(filing, stock_classes),
    ]
    if sign_catalog:
        findings.extend(sign_findings(filing, sign_catalog))
    return AuditReport(
        filing.id,
        len(filing.facts),
        len(filing.contexts),
        len(filing.units),
        checks,
        tuple(findings),
        filing.issues,
        stock_classes,
    )
