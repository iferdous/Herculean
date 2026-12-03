"""Filing identity and audit history records for the persistent store."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FilingMetadata:
    """An accession or local identity with optional source provenance."""

    filing_id: str
    accession: str | None = None
    ticker: str | None = None
    cik: str | None = None
    form: str | None = None
    period_end: str | None = None
    filed_date: str | None = None
    source_url: str | None = None
    kind: str = "local"


class MissingFiling(LookupError):
    """The requested filing or audit run has not been recorded."""


class FilingConflict(ValueError):
    """The same filing identity was presented with different source bytes."""
