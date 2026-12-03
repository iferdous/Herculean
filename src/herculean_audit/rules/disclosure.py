"""Check a reviewer-selected XBRL fact against an independently verified disclosure."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from herculean_audit.xbrl.model import Filing

USD = "{http://www.xbrl.org/2003/iso4217}USD"
SHARES = "{http://www.xbrl.org/2003/instance}shares"


@dataclass(frozen=True)
class Disclosure:
    """Expected number and unit, with an optional reporting instant."""

    value: Decimal
    measure: str
    instant: str | None = None

    def __post_init__(self):
        if not self.value.is_finite():
            raise ValueError("Expected disclosure value must be finite.")


@dataclass(frozen=True)
class DisclosureCheck:
    """The check outcome and replayable location of the observed fact."""

    status: Literal["matched", "review", "unavailable"]
    reasons: tuple[str, ...]
    fact_id: str
    observed_value: str | None = None
    observed_unit: str | None = None
    period_type: str | None = None
    period_end: str | None = None
    line: int | None = None


def _unit_text(numerator: tuple[str, ...], denominator: tuple[str, ...]) -> str:
    top = " × ".join(measure.rsplit("}", 1)[-1] for measure in numerator)
    if not denominator:
        return top
    bottom = " × ".join(measure.rsplit("}", 1)[-1] for measure in denominator)
    return f"{top} / {bottom}"


def check_disclosure(filing: Filing, fact_id: str, expected: Disclosure) -> DisclosureCheck:
    """Compare a unique fact to the supplied disclosure, without guessing the fact or unit."""
    matches = [fact for fact in filing.facts if fact.id == fact_id]
    if len(matches) != 1:
        reason = "Fact ID is ambiguous." if matches else "Fact ID was not found."
        return DisclosureCheck("unavailable", (reason,), fact_id)

    fact = matches[0]
    context = filing.contexts.get(fact.context_id)
    unit = filing.units.get(fact.unit_id) if fact.unit_id else None
    evidence = {
        "fact_id": fact_id,
        "observed_value": str(fact.value) if fact.value is not None and not fact.nil else None,
        "observed_unit": _unit_text(unit.numerator, unit.denominator) if unit else None,
        "period_type": context.period_type if context else None,
        "period_end": context.end if context else None,
        "line": fact.line,
    }

    if fact.value is None or fact.nil or unit is None or context is None:
        return DisclosureCheck(
            "unavailable", ("Numeric fact, context, or unit is missing.",), **evidence
        )

    reasons = []
    if unit.key != ((expected.measure,), ()):
        reasons.append("Tagged unit differs from the reviewed disclosure.")
    if fact.value != expected.value:
        reasons.append("Tagged numeric value differs from the reviewed disclosure.")
    if expected.instant and (context.period_type != "instant" or context.end != expected.instant):
        reasons.append("Tagged period differs from the reviewed reporting instant.")
    return DisclosureCheck("review" if reasons else "matched", tuple(reasons), **evidence)
