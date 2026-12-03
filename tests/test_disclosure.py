from dataclasses import replace
from decimal import Decimal

from herculean_audit.rules.disclosure import SHARES, USD, Disclosure, check_disclosure
from herculean_audit.xbrl.source import parse_source


def test_unit_and_period_mismatches_keep_the_tagged_value_and_line(balance_source):
    filing = parse_source(balance_source)
    result = check_disclosure(
        filing, "f-assets", Disclosure(Decimal(1234000), SHARES, "2022-09-30")
    )
    assert result.status == "review"
    assert len(result.reasons) == 2
    assert result.observed_value == "1234000"
    assert result.observed_unit == "USD"
    assert result.period_end == "2023-09-30"
    assert result.line == 13


def test_value_mismatch_and_exact_match(balance_source):
    filing = parse_source(balance_source)
    matched = check_disclosure(filing, "f-assets", Disclosure(Decimal(1234000), USD))
    scaled = check_disclosure(filing, "f-assets", Disclosure(Decimal(1234000000), USD))
    assert matched.status == "matched"
    assert scaled.status == "review"
    assert scaled.reasons == ("Tagged numeric value differs from the reviewed disclosure.",)


def test_duplicate_missing_and_nil_facts_are_unavailable(balance_source):
    filing = parse_source(balance_source)
    expected = Disclosure(Decimal(1234000), USD)
    assert check_disclosure(filing, "missing", expected).status == "unavailable"
    first, *rest = filing.facts
    filing.facts = (replace(first, nil=True), *rest)
    assert check_disclosure(filing, "f-assets", expected).status == "unavailable"
    filing.facts = (first, first, *rest)
    assert check_disclosure(filing, "f-assets", expected).reasons == ("Fact ID is ambiguous.",)


def test_divided_unit_is_not_a_currency_value(balance_source):
    filing = parse_source(balance_source)
    filing.units["USD"] = replace(filing.units["USD"], denominator=(SHARES,))
    result = check_disclosure(filing, "f-assets", Disclosure(Decimal(1234000), USD))
    assert result.status == "review"
    assert result.observed_unit == "USD / shares"
