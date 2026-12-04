"""XBRL facts and relationship records retain the information needed to audit a result."""

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Context:
    """A context's identity includes entity, period, and dimensional qualifiers."""

    id: str
    scheme: str
    entity: str
    period_type: str
    start: str | None
    end: str | None
    dimensions: tuple[tuple[str, str, str], ...]
    extra: tuple[tuple[str, str], ...] = ()

    @property
    def key(self) -> tuple:
        """Canonical comparison key independent of the instance-local ID."""
        return (
            self.scheme,
            self.entity,
            self.period_type,
            self.start,
            self.end,
            self.dimensions,
            self.extra,
        )


@dataclass(frozen=True)
class Unit:
    """A multiplicative or divided unit expressed as fully qualified measures."""

    id: str
    numerator: tuple[str, ...]
    denominator: tuple[str, ...] = ()

    @property
    def key(self) -> tuple:
        """Canonical unit key independent of instance-local IDs."""
        return self.numerator, self.denominator


@dataclass(frozen=True)
class Fact:
    """A tagged disclosure with the original textual value and XML location."""

    concept: str
    context_id: str
    unit_id: str | None
    raw_value: str
    value: Decimal | None
    decimals: int | str | None
    nil: bool
    id: str | None
    line: int


@dataclass(frozen=True)
class Relationship:
    """A linkbase arc together with the role and ordering needed to replay it."""

    kind: str
    role: str
    arcrole: str
    parent: str
    child: str
    order: Decimal
    weight: Decimal | None
    priority: int
    prohibited: bool
    target_role: str | None = None
    context_element: str | None = None
    usable: bool = True


@dataclass
class Filing:
    """One parsed instance and its available local taxonomy metadata."""

    id: str
    contexts: dict[str, Context]
    units: dict[str, Unit]
    facts: tuple[Fact, ...]
    relationships: tuple[Relationship, ...]
    labels: dict[str, str]
    issues: tuple[str, ...]
    role_definitions: dict[str, str] = field(default_factory=dict)
