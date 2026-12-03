from dataclasses import replace
from decimal import Decimal

import pytest

from herculean_audit.xbrl.source import parse_source
from herculean_audit.xbrl.xml import XbrlError


def test_preserves_company_extension_and_source_id(balance_source):
    filing = parse_source(balance_source)
    assert filing.contexts["current"].end == "2023-09-30"
    fact = filing.facts[0]
    assert fact.concept == "{urn:herculean:demo}Assets"
    assert fact.id == "f-assets"
    assert fact.value == Decimal("1234000")
    assert fact.decimals == -3
    assert len(filing.relationships) == 2
    assert not filing.issues


@pytest.mark.parametrize("document", [b"<malformed", b"<html/>", b"<!DOCTYPE root><root/>"])
def test_invalid_sources_fail_cleanly(balance_source, document):
    with pytest.raises(XbrlError):
        parse_source(replace(balance_source, instance=document))


def test_linkbase_changes_fingerprint(balance_source):
    changed = replace(balance_source, linkbases={})
    assert changed.instance_hash == balance_source.instance_hash
    assert changed.fingerprint != balance_source.fingerprint
