"""Public API request and stable error schemas."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AuditRequest(BaseModel):
    """Identify one persisted filing by its ID or exact input bundle fingerprint."""

    model_config = ConfigDict(extra="forbid")

    filing_id: str | None = Field(default=None, min_length=1, max_length=200)
    filing_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    explain: bool = False

    @model_validator(mode="after")
    def only_one_identity(self):
        """Require exactly one identity to disambiguate an audit request."""
        if bool(self.filing_id) == bool(self.filing_hash):
            raise ValueError("Provide exactly one filing_id or filing_hash")
        return self

    @property
    def identity(self) -> str:
        """The single supplied filing identifier."""
        return self.filing_id or self.filing_hash
