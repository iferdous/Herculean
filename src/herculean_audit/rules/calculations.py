"""Convert inconsistent calculation records into review findings."""

from herculean_audit.calcgraph.walk import CalcCheck
from herculean_audit.xbrl.model import Filing

from .model import Finding
from .taxonomy import local_name

VERSION = "1.0.0"


def calculation_findings(filing: Filing, checks: tuple[CalcCheck, ...]) -> list[Finding]:
    """Attach each failure to the exact reported fact and calculation role."""
    return [
        Finding(
            "CALC_SUM",
            VERSION,
            check.parent,
            filing.labels.get(check.parent, local_name(check.parent)),
            check.context_id,
            check.unit_id,
            check.parent_fact_id,
            check.parent_line,
            check.reported,
            check.expected,
            check.difference,
            check.tolerance,
            "The reported total and its weighted components have disjoint rounding ranges.",
            role=check.role,
        )
        for check in checks
        if check.status == "failed"
    ]
