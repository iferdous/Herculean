"""Produce replayable calculation evidence within the same context and unit."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext

from herculean_audit.xbrl.model import Fact, Filing, Relationship

from .graph import CalculationNetwork, networks
from .intervals import ARITHMETIC_PRECISION, ZERO, Interval, fact_interval


@dataclass(frozen=True)
class Contribution:
    """A sourced child value and its signed contribution to a total."""

    concept: str
    value: Decimal
    weight: Decimal
    interval: Interval
    fact_id: str | None
    line: int


@dataclass(frozen=True)
class CalcCheck:
    """A pass, failure, or explicit skip with the evidence that led to it."""

    role: str
    arcrole: str
    parent: str
    context_id: str
    unit_id: str
    status: str
    reason: str | None
    reported: Decimal | None
    expected: Decimal | None
    difference: Decimal | None
    reported_interval: Interval | None
    expected_interval: Interval | None
    parent_fact_id: str | None
    parent_line: int
    children: tuple[Contribution, ...]

    @property
    def tolerance(self) -> Decimal | None:
        """Return the allowed gap in the direction of the observed difference."""
        if (
            self.difference is None
            or self.reported_interval is None
            or self.expected_interval is None
        ):
            return None
        with localcontext() as ctx:
            ctx.prec = ARITHMETIC_PRECISION
            if self.difference >= ZERO:
                return (
                    self.reported
                    - self.reported_interval.low
                    + self.expected_interval.high
                    - self.expected
                )
            return (
                self.reported_interval.high
                - self.reported
                + self.expected
                - self.expected_interval.low
            )


@dataclass(frozen=True)
class NumericFact:
    """Duplicate observations with a compatible interval and canonical provenance."""

    fact: Fact
    interval: Interval


def select_numeric(facts: list[Fact]) -> NumericFact | None:
    """Intersect compatible duplicates and skip conflicting or incomplete duplicates."""
    if not facts or any(f.value is None or f.decimals is None or f.nil for f in facts):
        return None
    with localcontext() as ctx:
        ctx.prec = ARITHMETIC_PRECISION
        intervals = [fact_interval(fact) for fact in facts]
        merged = Interval(max(i.low for i in intervals), min(i.high for i in intervals))
        if merged.low > merged.high:
            return None
        fact = min(
            zip(facts, intervals, strict=True), key=lambda x: (x[1].high - x[1].low, x[0].line)
        )
    return NumericFact(fact[0], merged)


def numeric_groups(filing: Filing) -> dict[str, dict[tuple, list[Fact]]]:
    """Index facts by expanded concept, canonical context, and canonical unit."""
    index: dict[str, dict[tuple, list[Fact]]] = defaultdict(lambda: defaultdict(list))
    for fact in filing.facts:
        if fact.context_id in filing.contexts and fact.unit_id in filing.units:
            key = filing.contexts[fact.context_id].key, filing.units[fact.unit_id].key
            index[fact.concept][key].append(fact)
    return index


def _check(
    network: CalculationNetwork, parent: list[Fact], children: list[tuple[Relationship, list[Fact]]]
) -> CalcCheck:
    chosen = select_numeric(parent)
    base = chosen.fact if chosen else parent[0]
    fields = {
        "role": network.role,
        "arcrole": network.arcrole,
        "parent": base.concept,
        "context_id": base.context_id,
        "unit_id": base.unit_id,
        "parent_fact_id": base.id,
        "parent_line": base.line,
        "reported": base.value,
        "reported_interval": chosen.interval if chosen else None,
    }
    evidence = []
    reason = None
    if base.concept in network.cyclic:
        reason = "cyclic calculation network"
    elif base.concept in network.ambiguous:
        reason = "ambiguous calculation weights"
    elif chosen is None:
        reason = "parent value is nil, unsupported, or ambiguous"
    else:
        for arc, observations in children:
            child = select_numeric(observations)
            if child is None:
                state = "unusable" if observations else "missing"
                reason = f"{state} child {arc.child}"
                break
            evidence.append(
                Contribution(
                    arc.child,
                    child.fact.value,
                    arc.weight,
                    child.interval,
                    child.fact.id,
                    child.fact.line,
                )
            )
    if reason:
        return CalcCheck(
            **fields,
            status="skipped",
            reason=reason,
            expected=None,
            difference=None,
            expected_interval=None,
            children=tuple(evidence),
        )
    total = sum((item.weight * item.value for item in evidence), ZERO)
    interval = sum((item.interval.weighted(item.weight) for item in evidence), Interval(ZERO, ZERO))
    status = "passed" if chosen.interval.overlaps(interval) else "failed"
    return CalcCheck(
        **fields,
        status=status,
        reason=None,
        expected=total,
        difference=base.value - total,
        expected_interval=interval,
        children=tuple(evidence),
    )


def run_calculations(filing: Filing) -> tuple[CalcCheck, ...]:
    """Replay each applicable parent and record skips for incomplete calculations."""
    facts = numeric_groups(filing)
    checks = []
    with localcontext() as ctx:
        ctx.prec = ARITHMETIC_PRECISION
        for network in networks(filing.relationships):
            for parent, arcs in network.edges.items():
                arcs.sort(key=lambda arc: (arc.order, arc.child))
                for key, parent_facts in facts.get(parent, {}).items():
                    children = [(arc, facts.get(arc.child, {}).get(key, [])) for arc in arcs]
                    checks.append(_check(network, parent_facts, children))
    return tuple(checks)
