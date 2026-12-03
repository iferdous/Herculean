"""Explain existing findings without changing the deterministic audit."""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from .budget import BudgetExceeded, BudgetLedger
from .citations import citations

LOGGER = logging.getLogger(__name__)
OUTPUT_LIMIT = 64
MAX_FILING_COST = Decimal("0.10")
FOCI = ("arithmetic", "source", "context")


@dataclass(frozen=True)
class Selection:
    """A provider's response and actual billed token counts."""

    focus: str
    citation_key: str
    input_tokens: int
    output_tokens: int


class Selector(Protocol):
    """Optional model interface with a configured maximum request cost."""

    model: str

    def maximum_cost(self) -> Decimal:
        """Price upper bound using the configured model limits."""

    def generate(self, prompt: dict) -> Selection:
        """Choose a review focus and evidence key from the supplied options."""

    def cost(self, selection: Selection) -> Decimal:
        """Calculate billed cost from provider usage."""


def _text(finding: dict, focus: str) -> str:
    if focus == "source":
        return f"{finding['message']} Check the tagged value at XML line {finding['line']}."
    if focus == "context":
        return f"{finding['message']} Compare facts for context {finding['context_id']}."
    return f"{finding['message']} Reported {finding['reported']}, expected {finding['expected']}."


def explain(
    report: dict,
    *,
    requested: bool = False,
    selector: Selector | None = None,
    ledger: BudgetLedger | None = None,
) -> dict:
    """Render citations and text, optionally allowing one bounded model selection."""
    explanations = []
    status = "template"
    public = report.get("source_kind") in {"edgar", "public-replay", "synthetic"}
    for index, finding in enumerate(report["findings"]):
        evidence = citations(report, finding)
        chosen = evidence[0]["key"]
        focus = "arithmetic" if finding["tolerance"] is not None else "context"
        mode = "template"
        if requested and index == 0:
            if not public or selector is None or ledger is None:
                status = "unavailable"
            else:
                try:
                    amount = selector.maximum_cost()
                    if amount > MAX_FILING_COST:
                        raise BudgetExceeded("Filing explanation exceeds its cost cap")
                    reservation = ledger.reserve(selector.model, amount)
                    selection = selector.generate(
                        {
                            "rule": finding["rule_id"],
                            "options": list(FOCI),
                            "evidence_keys": [item["key"] for item in evidence[:24]],
                        }
                    )
                    ledger.settle(
                        reservation,
                        selector.cost(selection),
                        selection.input_tokens,
                        selection.output_tokens,
                    )
                    if selection.focus not in FOCI or selection.citation_key not in {
                        item["key"] for item in evidence[:24]
                    }:
                        raise ValueError("Unrecognized focus or citation")
                    focus, chosen = selection.focus, selection.citation_key
                    mode = status = "model-selected"
                except BudgetExceeded:
                    status = "budget"
                except Exception as exc:
                    LOGGER.info("Explainer fallback: %s", type(exc).__name__)
                    status = "fallback"
        explanations.append(
            {
                "finding_index": index,
                "mode": mode,
                "text": _text(finding, focus),
                "selected_citation": chosen,
                "citations": evidence,
            }
        )
    return {**report, "explanations": explanations, "explanation_status": status}
