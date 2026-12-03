"""Exact rounded-value intervals for supported XBRL monetary arithmetic."""

from dataclasses import dataclass
from decimal import Decimal

from herculean_audit.xbrl.model import Fact

ZERO = Decimal(0)
HALF = Decimal("0.5")
# Input decimals and decimal lexical lengths are bounded by the parser.
ARITHMETIC_PRECISION = 1024


@dataclass(frozen=True)
class Interval:
    """A closed range representing the uncertainty from rounding."""

    low: Decimal
    high: Decimal

    def __add__(self, other: "Interval") -> "Interval":
        return Interval(self.low + other.low, self.high + other.high)

    def weighted(self, weight: Decimal) -> "Interval":
        """Multiply this interval, reversing the bounds for a negative weight."""
        low, high = self.low * weight, self.high * weight
        return Interval(min(low, high), max(low, high))

    def overlaps(self, other: "Interval") -> bool:
        """Return whether the paths can express the same unrounded value."""
        return self.low <= other.high and other.low <= self.high


def fact_interval(fact: Fact) -> Interval:
    """Convert a supported numeric fact into its XBRL rounding interval."""
    if fact.value is None or fact.decimals is None:
        raise ValueError("Fact lacks a supported numeric value or accuracy")
    radius = ZERO if fact.decimals == "INF" else HALF.scaleb(-int(fact.decimals))
    return Interval(fact.value - radius, fact.value + radius)
