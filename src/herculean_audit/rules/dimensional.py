"""Check flat stock-class totals in supported primary-statement tables."""

import re
from collections import defaultdict
from decimal import Decimal, localcontext

from herculean_audit.calcgraph.intervals import ARITHMETIC_PRECISION, ZERO, Interval
from herculean_audit.calcgraph.walk import CalcCheck, Contribution, numeric_groups, select_numeric
from herculean_audit.xbrl.model import Fact, Filing, Relationship

from .disclosure import USD
from .model import Finding
from .taxonomy import is_standard, local_name

RULE_ID = "DQC.US.0117.9574"
VERSION = "stock-class-preview.1"
AXIS = "StatementClassOfStockAxis"
CONCEPTS = frozenset(
    (
        "StockholdersEquity",
        "PreferredStockValue",
        "CommonStockValue",
        "NetIncomeLoss",
        "DividendsCommonStock",
    )
)
DIMENSIONS = "http://xbrl.org/int/dim/arcrole/"
STATEMENT = re.compile(
    r"^\s*\d+\s*-\s*Statement\s*-\s*(?:Condensed\s+)?(?:Consolidated\s+)?"
    r"(?:Balance\s+Sheets?|Statements?\s+of\s+(?:Financial\s+Position|"
    r"Operations|Income|Cash\s+Flows?))\b",
    re.IGNORECASE,
)


def _table(arcs: list[Relationship]) -> tuple[str, str, tuple[str, ...], set[str]] | None:
    # Limit the preview to one local, positive cube. Arc overrides and ELR changes
    # require full dimensional relationship-set resolution.
    if any(arc.target_role or arc.priority or arc.prohibited for arc in arcs):
        return None
    by_type: dict[str, list[Relationship]] = defaultdict(list)
    for arc in arcs:
        if arc.arcrole.startswith(DIMENSIONS):
            by_type[arc.arcrole.removeprefix(DIMENSIONS)].append(arc)
    if len(by_type["all"]) != 1 or by_type["notAll"]:
        return None
    cube = by_type["all"][0]
    axes = [arc.child for arc in by_type["hypercube-dimension"] if arc.parent == cube.child]
    if (
        len(axes) != 1
        or not is_standard(axes[0], "us-gaap", AXIS)
        or cube.context_element not in {"segment", "scenario"}
    ):
        return None
    axis = axes[0]
    domains = [arc.child for arc in by_type["dimension-domain"] if arc.parent == axis]
    defaults = [arc.child for arc in by_type["dimension-default"] if arc.parent == axis]
    if len(domains) != 1 or defaults != domains or not domains[0].startswith("{"):
        return None
    children: dict[str, list[Relationship]] = defaultdict(list)
    for arc in by_type["domain-member"]:
        children[arc.parent].append(arc)
    members = children[domains[0]]
    if not members or any(
        not arc.usable or not arc.child.startswith("{") or children.get(arc.child)
        for arc in members
    ):
        return None
    concepts = set()
    pending = [cube.parent]
    while pending:
        concept = pending.pop()
        if concept in concepts:
            continue
        concepts.add(concept)
        pending.extend(arc.child for arc in children[concept])
    return axis, cube.context_element, tuple(sorted({arc.child for arc in members})), concepts


def _check(
    role: str, axis: str, totals: list[Fact], members: list[tuple[str, list[Fact]]]
) -> CalcCheck:
    total = select_numeric(totals)
    base = total.fact if total else totals[0]
    children = []
    reason = None if total else "aggregate value is nil, unsupported, or ambiguous"
    if total:
        for member, observations in members:
            chosen = select_numeric(observations)
            if not chosen:
                reason = f"{'unusable' if observations else 'missing'} stock-class member {member}"
                break
            children.append(
                Contribution(
                    member,
                    chosen.fact.value,
                    Decimal(1),
                    chosen.interval,
                    chosen.fact.id,
                    chosen.fact.line,
                )
            )
    expected = expected_interval = difference = None
    status = "skipped"
    if reason is None:
        expected = sum((member.value for member in children), ZERO)
        expected_interval = sum((member.interval for member in children), Interval(ZERO, ZERO))
        difference = base.value - expected
        status = "passed" if total.interval.overlaps(expected_interval) else "failed"
    return CalcCheck(
        role,
        axis,
        base.concept,
        base.context_id,
        base.unit_id,
        status,
        reason,
        base.value,
        expected,
        difference,
        total.interval if total else None,
        expected_interval,
        base.id,
        base.line,
        tuple(children),
    )


def dimensional_checks(filing: Filing) -> tuple[CalcCheck, ...]:
    """Compare consolidated USD facts with the declared flat stock-class membership."""
    roles: dict[str, list[Relationship]] = defaultdict(list)
    for arc in filing.relationships:
        if arc.kind == "def":
            roles[arc.role].append(arc)
    tables = {}
    for role, arcs in roles.items():
        definition = filing.role_definitions.get(role, "")
        if STATEMENT.match(definition) and "parenthetical" not in definition.lower():
            if table := _table(arcs):
                tables[role] = table
    if not tables:
        return ()
    groups = numeric_groups(filing)
    checks = []
    with localcontext() as ctx:
        ctx.prec = ARITHMETIC_PRECISION
        for role, (axis, location, members, concepts) in tables.items():
            for concept in sorted(concepts & groups.keys()):
                name = local_name(concept)
                if name not in CONCEPTS or not is_standard(concept, "us-gaap", name):
                    continue
                observations = groups[concept]
                for (context, unit), totals in observations.items():
                    if unit != ((USD,), ()) or context[5] or context[6]:
                        continue
                    children = [
                        (
                            member,
                            observations.get(
                                ((*context[:5], ((location, axis, member),), ()), unit), []
                            ),
                        )
                        for member in members
                    ]
                    checks.append(_check(role, axis, totals, children))
    return tuple(checks)


def dimensional_findings(filing: Filing, checks: tuple[CalcCheck, ...]) -> list[Finding]:
    """Attach the contributing stock classes and their source locations."""
    return [
        Finding(
            RULE_ID,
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
            "The consolidated total differs from the declared stock classes: "
            + ", ".join(
                f"{local_name(child.concept)} (XML line {child.line})" for child in check.children
            )
            + ".",
            role=check.role,
        )
        for check in checks
        if check.status == "failed"
    ]
