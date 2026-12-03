from dataclasses import replace
from decimal import Decimal
from hashlib import sha256

import pytest

from herculean_audit.rules.engine import audit, rule_versions
from herculean_audit.rules.sign import parse_sign_catalog
from herculean_audit.xbrl.source import parse_source

SAMPLE = b"1,DemoExpense\n"


def test_sign_catalog_requires_verified_and_unique_data():
    with pytest.raises(ValueError, match="hash"):
        parse_sign_catalog(SAMPLE, "wrong-hash")
    duplicate = SAMPLE + SAMPLE
    with pytest.raises(ValueError, match="Duplicate"):
        parse_sign_catalog(duplicate, sha256(duplicate).hexdigest())


def test_sign_rule_scope_and_cache_version(balance_source):
    filing = parse_source(balance_source)
    form = replace(
        filing.facts[0],
        concept="{https://xbrl.sec.gov/dei/2023}DocumentType",
        raw_value="10-Q",
        unit_id=None,
        value=None,
    )
    expense = replace(
        filing.facts[1],
        concept="{http://fasb.org/us-gaap/2023}DemoExpense",
        raw_value="-5",
        value=Decimal("-5"),
    )
    filing.facts = (form, expense)
    catalog = parse_sign_catalog(SAMPLE, sha256(SAMPLE).hexdigest())
    assert audit(filing).findings == ()
    (finding,) = audit(filing, catalog).findings
    assert finding.rule_id == "DQC.US.0015.1"
    assert finding.rule_version == rule_versions(catalog)["DQC.US.0015"]
    filing.contexts["current"] = replace(
        filing.contexts["current"],
        dimensions=(("segment", "{urn:demo}Axis", "{urn:demo}Member"),),
    )
    assert audit(filing, catalog).findings == ()
