"""Optional Responses API adapter for bounded, structured evidence selection."""

import json
import os
from dataclasses import dataclass
from decimal import Decimal

import httpx

from .explain import OUTPUT_LIMIT, Selection

API_URL = "https://api.openai.com/v1/responses"
MILLION = Decimal(1_000_000)
INSTRUCTIONS = (
    "Choose the most useful review focus and one evidence key. "
    "Use only the supplied focus options and evidence keys. "
    "Output a JSON object with focus and citation_key. The review verdict is fixed."
)


@dataclass(frozen=True)
class OpenAISelector:
    """Price model usage conservatively with explicit operator-supplied rates."""

    key: str
    model: str
    input_rate: Decimal
    output_rate: Decimal
    max_input_tokens: int

    def __post_init__(self):
        if not self.model or self.max_input_tokens < 1024:
            raise ValueError("Configure a pinned model and its full context size")
        if any(not rate.is_finite() or rate <= 0 for rate in (self.input_rate, self.output_rate)):
            raise ValueError("Configure positive per-million-token prices for the chosen model")

    @classmethod
    def from_environment(cls) -> "OpenAISelector | None":
        """Enable live requests only when explicitly configured at startup."""
        if os.getenv("HERCULEAN_ENABLE_PAID_EXPLAINER") != "1":
            return None
        return cls(
            os.environ["OPENAI_API_KEY"],
            os.environ["HERCULEAN_OPENAI_MODEL"],
            Decimal(os.environ["HERCULEAN_OPENAI_INPUT_USD_PER_MILLION"]),
            Decimal(os.environ["HERCULEAN_OPENAI_OUTPUT_USD_PER_MILLION"]),
            int(os.environ["HERCULEAN_OPENAI_CONTEXT_TOKENS"]),
        )

    def maximum_cost(self) -> Decimal:
        """Reserve full context input at undiscounted rates plus the output limit."""
        return (self.input_rate * self.max_input_tokens + self.output_rate * OUTPUT_LIMIT) / MILLION

    def cost(self, selection: Selection) -> Decimal:
        """Compute the conservative cost using reported usage and undiscounted rates."""
        return (
            self.input_rate * selection.input_tokens + self.output_rate * selection.output_tokens
        ) / MILLION

    def generate(self, prompt: dict) -> Selection:
        """Request one structured selection, without retries or external tools."""
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["focus", "citation_key"],
            "properties": {
                "focus": {"type": "string", "enum": prompt["options"]},
                "citation_key": {"type": "string", "enum": prompt["evidence_keys"]},
            },
        }
        with httpx.Client(timeout=12) as client:
            response = client.post(
                API_URL,
                headers={"Authorization": f"Bearer {self.key}"},
                json={
                    "model": self.model,
                    "instructions": INSTRUCTIONS,
                    "input": json.dumps(prompt),
                    "max_output_tokens": OUTPUT_LIMIT,
                    "store": False,
                    "text": {
                        "format": {
                            "type": "json_schema",
                            "name": "audit_review_focus",
                            "strict": True,
                            "schema": schema,
                        }
                    },
                },
            )
            response.raise_for_status()
            data = response.json()
        output = next(
            (
                part["text"]
                for item in data.get("output", [])
                for part in item.get("content", [])
                if part.get("type") == "output_text"
            ),
            "{}",
        )
        usage = data["usage"]
        try:
            result = json.loads(output)
            if not isinstance(result, dict):
                result = {}
        except ValueError:
            result = {}
        return Selection(
            result.get("focus", ""),
            result.get("citation_key", ""),
            usage["input_tokens"],
            usage["output_tokens"],
        )
