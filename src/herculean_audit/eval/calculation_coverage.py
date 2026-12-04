"""Classify calculation skips without changing the audit response or verdict."""

from herculean_audit.calcgraph.walk import CalcCheck, select_numeric
from herculean_audit.xbrl.model import Fact, Filing

REASONS = {
    "cyclic calculation network": "cyclic",
    "ambiguous calculation weights": "ambiguous_weights",
}


def _conflicting(facts: list[Fact]) -> bool:
    # The walk already rejected this group. If every fact has a value and accuracy,
    # the remaining way to reject it is an empty intersection of rounding intervals.
    return len(facts) > 1 and all(
        fact.value is not None and fact.decimals is not None and not fact.nil for fact in facts
    )


def _more_specific_dimension(candidates: dict, context: tuple, unit: tuple) -> bool:
    for (child_context, child_unit), observations in candidates.items():
        if (
            child_unit == unit
            and child_context[:5] == context[:5]
            and child_context[6] == context[6]
            and set(context[5]) < set(child_context[5])
            and select_numeric(observations) is not None
        ):
            return True
    return False


def classify_skip(filing: Filing, check: CalcCheck, groups: dict) -> str:
    """Explain the walk's first blocker and distinguish a nearby dimensional child."""
    if check.status != "skipped" or check.reason is None:
        raise ValueError("A calculation skip requires an underlying reason")
    reason = check.reason
    if reason in REASONS:
        return REASONS[reason]

    context = filing.contexts[check.context_id].key
    unit = filing.units[check.unit_id].key
    if reason.startswith("missing child "):
        child = reason.removeprefix("missing child ")
        if child.startswith("urn:herculean:unresolved:"):
            return "unresolved_concept"
        if child.startswith("urn:herculean:invalid-arc:"):
            return "invalid_arc"
        if _more_specific_dimension(groups.get(child, {}), context, unit):
            return "unsupported_dimension"
        return "missing_child"

    if reason.startswith("unusable child "):
        concept = reason.removeprefix("unusable child ")
    elif reason == "parent value is nil, unsupported, or ambiguous":
        concept = check.parent
    else:
        return "other"
    observations = groups.get(concept, {}).get((context, unit), [])
    return "conflicting_duplicate" if _conflicting(observations) else "other"
