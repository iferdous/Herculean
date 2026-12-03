from collections import Counter
from dataclasses import replace
from decimal import Decimal

from herculean_audit.eval.matcher import AssertionKey, evaluate
from herculean_audit.rules.balance import balance_findings
from herculean_audit.rules.dates import date_findings
from herculean_audit.rules.engine import audit
from herculean_audit.xbrl.source import parse_source


def test_finding_exposes_source_and_exact_amounts(balance_source):
    report = audit(parse_source(balance_source)).to_dict()
    assert report["summary"] == {"passed": 0, "failed": 1, "skipped": 0}
    (finding,) = report["findings"]
    assert finding["rule_id"] == "CALC_SUM"
    assert finding["fact_id"] == "f-assets"
    assert finding["difference"] == "4000"
    assert finding["expected"] == "1230000"


def test_balance_applies_same_context_tolerance_and_standard_taxonomy(balance_source):
    filing = parse_source(balance_source)
    assert balance_findings(filing) == []
    gaap = "{http://fasb.org/us-gaap/2023}"
    reported = replace(filing.facts[0], concept=gaap + "Assets")
    expected = replace(reported, concept=gaap + "LiabilitiesAndStockholdersEquity")
    filing.facts = (reported, replace(expected, value=Decimal("1232000")))
    assert balance_findings(filing) == []
    filing.facts = (reported, replace(expected, value=Decimal("1231000")))
    (finding,) = balance_findings(filing)
    assert finding.rule_id == "DQC.US.0004.16"
    assert finding.tolerance == 2000


def test_shares_date_handles_excluded_forms_and_boundary(balance_source):
    filing = parse_source(balance_source)
    dei = "{http://xbrl.sec.gov/dei/2023}"
    base = filing.facts[0]
    filing.facts = (
        replace(base, concept=dei + "DocumentPeriodEndDate", raw_value="2023-12-31", unit_id=None),
        replace(base, concept=dei + "DocumentType", raw_value="10-K", unit_id=None),
        replace(base, concept=dei + "EntityCommonStockSharesOutstanding"),
    )
    (finding,) = date_findings(filing)
    assert finding.rule_id == "DQC.US.0005.17"
    filing.facts = (filing.facts[0], replace(filing.facts[1], raw_value="S-1"), filing.facts[2])
    assert date_findings(filing) == []
    filing.facts = (
        replace(filing.facts[0], raw_value="2023-09-30"),
        replace(filing.facts[1], raw_value="10-K"),
        filing.facts[2],
    )
    assert date_findings(filing) == []


def test_duplicate_predictions_do_not_count_as_duplicate_matches():
    labelled = AssertionKey("R", "F", "A", "C")
    missed = AssertionKey("R", "F", "B", "C")
    result = evaluate(Counter({labelled: 1, missed: 1}), Counter({labelled: 2}))
    assert result["overall"] == {
        "matched": 1,
        "prediction_only": 1,
        "label_only": 1,
        "precision": 0.5,
        "recall": 0.5,
        "f1": 0.5,
    }
