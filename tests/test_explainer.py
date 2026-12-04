import json
from decimal import Decimal

import httpx

from herculean_audit.explainer.budget import BudgetLedger
from herculean_audit.explainer.explain import MAX_FILING_COST, OUTPUT_LIMIT, Selection, explain
from herculean_audit.explainer.openai_provider import OpenAISelector
from herculean_audit.rules.engine import audit
from herculean_audit.xbrl.source import parse_source


class MockSelector:
    model = "test-provider"

    def __init__(self, citation):
        self.calls = 0
        self.citation = citation

    def maximum_cost(self, _prompt):
        return Decimal("0.01")

    def generate(self, _prompt):
        self.calls += 1
        return Selection("source", self.citation, 4, 3)

    def cost(self, _selection):
        return Decimal("0.003")


def test_citation_pointers_and_grounded_text(balance_source):
    report = audit(parse_source(balance_source)).to_dict()
    explanation = explain(report)["explanations"][0]
    expected_ids = ["f-assets", "f-liabilities", "f-equity"]
    assert [c["fact_id"] for c in explanation["citations"]] == expected_ids
    lines = balance_source.instance.decode().splitlines()
    for pointer in explanation["citations"]:
        assert pointer["fact_id"] in lines[pointer["line"] - 1]
        assert pointer["value"] in lines[pointer["line"] - 1]
    assert "1234000" in explanation["text"]


def test_model_cannot_invent_citation_or_change_audit(tmp_path, balance_source):
    raw = audit(parse_source(balance_source)).to_dict()
    report = dict(raw, source_kind="synthetic")
    ledger = BudgetLedger(tmp_path / "budget.sqlite")
    result = explain(report, requested=True, selector=MockSelector("fake-citation"), ledger=ledger)
    assert result["explanation_status"] == "fallback"
    assert result["findings"] == report["findings"]
    assert result["explanations"][0]["selected_citation"] == "reported"
    assert ledger.committed_usd() == Decimal("0.003")


def test_explainer_respects_budget_and_local_uploads(tmp_path, balance_source):
    report = audit(parse_source(balance_source)).to_dict()
    selector = MockSelector("child-1")
    zero = BudgetLedger(tmp_path / "zero.sqlite", Decimal(0))
    assert (
        explain(
            dict(report, source_kind="synthetic"), requested=True, selector=selector, ledger=zero
        )["explanation_status"]
        == "budget"
    )
    assert selector.calls == 0
    ledger = BudgetLedger(tmp_path / "enabled.sqlite")
    assert (
        explain(
            dict(report, source_kind="upload"), requested=True, selector=selector, ledger=ledger
        )["explanation_status"]
        == "unavailable"
    )
    assert selector.calls == 0
    result = explain(
        dict(report, source_kind="synthetic"), requested=True, selector=selector, ledger=ledger
    )
    assert selector.calls == 1
    assert result["explanations"][0]["selected_citation"] == "child-1"


def test_openai_reserves_only_the_selection_request(tmp_path, balance_source, monkeypatch):
    selector = OpenAISelector(
        "test-key", "gpt-5.2-2025-12-11", Decimal("1.75"), Decimal("14"), 400_000
    )
    ledger = BudgetLedger(tmp_path / "budget.sqlite")
    calls = []

    def respond(request):
        body = json.loads(request.content)
        prompt = json.loads(body["input"])
        calls.append(prompt)
        assert body["max_output_tokens"] == OUTPUT_LIMIT == 64
        assert body["store"] is False
        assert "tools" not in body
        assert prompt["evidence_keys"] == ["reported", "child-1", "child-2"]
        assert (
            Decimal(0) < ledger.committed_usd() == selector.maximum_cost(prompt) < MAX_FILING_COST
        )
        return httpx.Response(
            200,
            json={
                "output": [
                    {
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps({"focus": "source", "citation_key": "child-1"}),
                            }
                        ]
                    }
                ],
                "usage": {"input_tokens": 340, "output_tokens": 20},
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "Client", lambda **_kwargs: client)
    report = dict(audit(parse_source(balance_source)).to_dict(), source_kind="synthetic")
    result = explain(report, requested=True, selector=selector, ledger=ledger)

    assert len(calls) == 1
    assert result["explanation_status"] == "model-selected"
    assert result["findings"] == report["findings"]
    assert result["explanations"][0]["selected_citation"] == "child-1"
    assert ledger.committed_usd() == Decimal("0.000875")


def test_oversized_evidence_refuses_before_reserving_or_calling(
    tmp_path, balance_source, monkeypatch
):
    def unexpected_request(**_kwargs):
        raise AssertionError("Over-budget evidence reached the provider")

    selector = OpenAISelector(
        "test-key", "gpt-5.2-2025-12-11", Decimal("1.75"), Decimal("14"), 400_000
    )
    ledger = BudgetLedger(tmp_path / "budget.sqlite")
    evidence = [{"key": str(index) + "a" * 4_000} for index in range(12)]
    monkeypatch.setattr("herculean_audit.explainer.explain.citations", lambda *_args: evidence)
    monkeypatch.setattr(httpx, "Client", unexpected_request)
    report = dict(audit(parse_source(balance_source)).to_dict(), source_kind="synthetic")
    result = explain(report, requested=True, selector=selector, ledger=ledger)

    assert result["explanation_status"] == "budget"
    assert ledger.committed_usd() == Decimal(0)
