from dataclasses import replace
from decimal import Decimal

import pytest

from herculean_audit.calcgraph.walk import run_calculations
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


def test_unresolved_locator_never_produces_partial_total(balance_source):
    source = replace(
        balance_source,
        linkbases={"cal": balance_source.linkbases["cal"].replace(b"#demo_Equity", b"#invalid")},
    )
    filing = parse_source(source)
    assert "Unresolved concept locator" in " ".join(filing.issues)
    (check,) = run_calculations(filing)
    assert check.status == "skipped"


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


def test_cycle_is_skipped(balance_source):
    filing = parse_source(balance_source)
    original = filing.relationships[0]
    filing.relationships += (replace(original, parent=original.child, child=original.parent),)
    assert {c.reason for c in run_calculations(filing)} == {"cyclic calculation network"}
