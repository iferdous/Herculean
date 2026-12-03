"""Shared output contract for deterministic filing-quality checks."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True)
class Finding:
    """One observed issue with its rule version and supporting XML location."""

    rule_id: str
    rule_version: str
    concept: str
    label: str
    context_id: str
    unit_id: str | None
    fact_id: str | None
    line: int
    reported: Decimal | str
    expected: Decimal | str
    difference: Decimal | int | None
    tolerance: Decimal | None
    message: str
    severity: Literal["review"] = "review"
    role: str | None = None
