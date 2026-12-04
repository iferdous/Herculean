from dataclasses import replace
from decimal import Decimal
from random import Random

import pytest
from lxml import etree

from herculean_audit.calcgraph.walk import numeric_groups, run_calculations
from herculean_audit.eval.calculation_coverage import classify_skip
from herculean_audit.xbrl.source import parse_source


@pytest.mark.parametrize(
    ("value", "status"), [(b"1230000", "passed"), (b"1230400", "passed"), (b"2230000", "failed")]
)
def test_rounding_and_weighted_sum(balance_source, value, status):
    source = replace(balance_source, instance=balance_source.instance.replace(b"1234000", value))
    (check,) = run_calculations(parse_source(source))
    assert check.status == status
    assert check.difference == Decimal(value.decode()) - Decimal("1230000")
    assert check.expected == sum(c.value * c.weight for c in check.children)
    assert check.tolerance == Decimal("1500")


@pytest.mark.parametrize("missing_child", [False, True])
def test_generated_bundles_preserve_signed_arithmetic_and_missing_coverage(
    balance_source, missing_child
):
    random = Random(45)
    for _ in range(128):
        liabilities, equity = (random.randint(-100_000, 100_000) for _ in range(2))
        weights = random.choices([-1, 1], k=2)
        decimals = random.randint(-3, 3)
        difference = random.choice([-5000, 0, 5000])
        expected = liabilities * weights[0] + equity * weights[1]

        instance = etree.fromstring(balance_source.instance)
        assets_fact, liabilities_fact, equity_fact = instance.findall("{urn:herculean:demo}*")
        for fact, value in zip(
            (assets_fact, liabilities_fact, equity_fact),
            (expected + difference, liabilities, equity),
            strict=True,
        ):
            fact.text = str(value)
            fact.set("decimals", str(decimals))
        if missing_child:
            instance.remove(equity_fact)

        linkbase = etree.fromstring(balance_source.linkbases["cal"])
        arcs = linkbase.findall(".//{http://www.xbrl.org/2003/linkbase}calculationArc")
        for arc, weight in zip(arcs, weights, strict=True):
            arc.set("weight", str(weight))

        source = replace(
            balance_source,
            instance=etree.tostring(instance),
            linkbases={"cal": etree.tostring(linkbase)},
        )
        (check,) = run_calculations(parse_source(source))
        if missing_child:
            assert check.status == "skipped"
            assert check.reason.startswith("missing child")
        else:
            assert check.status == ("failed" if difference else "passed")
            assert check.expected == expected == sum(c.value * c.weight for c in check.children)
            assert check.difference == difference
            assert check.tolerance == Decimal("1.5") * Decimal(10) ** -decimals


def test_negative_weight(balance_source):
    filing = parse_source(balance_source)
    filing.relationships = (
        filing.relationships[0],
        replace(filing.relationships[1], weight=Decimal(-1)),
    )
    (check,) = run_calculations(filing)
    assert check.expected == Decimal("370000")
    assert check.expected_interval.low == Decimal("369000")
    assert check.expected_interval.high == Decimal("371000")


def test_missing_or_cross_period_child_is_explicit_skip(balance_source):
    filing = parse_source(balance_source)
    filing.contexts["prior"] = replace(filing.contexts["current"], end="2022-09-30", id="prior")
    filing.facts = (*filing.facts[:2], replace(filing.facts[2], context_id="prior"))
    (check,) = run_calculations(filing)
    assert check.status == "skipped"
    assert check.reason.startswith("missing child")
    assert classify_skip(filing, check, numeric_groups(filing)) == "missing_child"


def test_coverage_identifies_a_more_specific_dimensional_child(balance_source):
    filing = parse_source(balance_source)
    filing.contexts["segment"] = replace(
        filing.contexts["current"],
        id="segment",
        dimensions=(("segment", "{urn:example}Axis", "{urn:example}Member"),),
    )
    filing.facts = (*filing.facts[:2], replace(filing.facts[2], context_id="segment"))
    (check,) = run_calculations(filing)
    assert classify_skip(filing, check, numeric_groups(filing)) == "unsupported_dimension"


def test_unresolved_locator_never_produces_partial_total(balance_source):
    source = replace(
        balance_source,
        linkbases={"cal": balance_source.linkbases["cal"].replace(b"#demo_Equity", b"#invalid")},
    )
    filing = parse_source(source)
    assert "Unresolved concept locator" in " ".join(filing.issues)
    (check,) = run_calculations(filing)
    assert check.status == "skipped"
    assert classify_skip(filing, check, numeric_groups(filing)) == "unresolved_concept"


def test_equivalent_context_ids_match_but_conflicting_duplicates_skip(balance_source):
    filing = parse_source(balance_source)
    filing.contexts["alias"] = replace(filing.contexts["current"], id="alias")
    child = replace(filing.facts[2], context_id="alias")
    filing.facts = (*filing.facts[:2], child)
    assert run_calculations(filing)[0].status == "failed"
    filing.facts += (replace(child, value=Decimal("1")),)
    (check,) = run_calculations(filing)
    assert check.status == "skipped"
    assert check.reason.startswith("unusable child")
    assert classify_skip(filing, check, numeric_groups(filing)) == "conflicting_duplicate"


def test_cycle_is_skipped(balance_source):
    filing = parse_source(balance_source)
    original = filing.relationships[0]
    filing.relationships += (replace(original, parent=original.child, child=original.parent),)
    checks = run_calculations(filing)
    assert {c.reason for c in checks} == {"cyclic calculation network"}
    groups = numeric_groups(filing)
    assert {classify_skip(filing, check, groups) for check in checks} == {"cyclic"}


def test_deep_network_marks_only_the_actual_cycle(balance_source):
    from herculean_audit.calcgraph.graph import networks

    filing = parse_source(balance_source)
    template = filing.relationships[0]
    arcs = [replace(template, parent=str(n), child=str(n + 1)) for n in range(2000)]
    arcs += [replace(template, parent="1999", child="1998")]
    (network,) = networks(tuple(arcs))
    assert network.cyclic == {"1998", "1999"}


def test_other_units_and_distinct_roles_never_fill_missing_children(balance_source):
    filing = parse_source(balance_source)
    filing.units["EUR"] = replace(
        filing.units["USD"], id="EUR", numerator=("{http://www.xbrl.org/2003/iso4217}EUR",)
    )
    filing.facts = (*filing.facts[:2], replace(filing.facts[2], unit_id="EUR"))
    filing.relationships = (
        *filing.relationships,
        replace(filing.relationships[0], role="urn:independent-role"),
    )
    checks = {check.role: check for check in run_calculations(filing)}
    assert checks["http://www.xbrl.org/2003/role/link"].status == "skipped"
    assert len(checks["urn:independent-role"].children) == 1
