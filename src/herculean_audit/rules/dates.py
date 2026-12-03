"""Selected US-GAAP context date checks derived from DQC US 0005."""

from datetime import date

from herculean_audit.xbrl.model import Filing

from .model import Finding
from .taxonomy import is_standard, local_name

VERSION = "dqc-v31.0.6-2023-preview.1"
PERIODIC_FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A"}


def _date(text: str | None) -> date | None:
    if text is None or len(text) != 10:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def document_values(filing: Filing, name: str) -> set[str]:
    """Collect non-nil DEI metadata outside dimensional contexts."""
    return {
        f.raw_value
        for f in filing.facts
        if is_standard(f.concept, "dei", name)
        and not f.nil
        and f.context_id in filing.contexts
        and not filing.contexts[f.context_id].dimensions
    }


def date_findings(filing: Filing) -> list[Finding]:
    """Compare supported disclosure contexts with one unambiguous reporting period."""
    form = document_values(filing, "DocumentType")
    periods = document_values(filing, "DocumentPeriodEndDate")
    if len(form) != 1 or not form <= PERIODIC_FORMS or len(periods) != 1:
        return []
    end = _date(next(iter(periods)))
    if end is None:
        return []
    findings = []
    for fact in filing.facts:
        context = filing.contexts.get(fact.context_id)
        if context is None or fact.nil or (when := _date(context.end)) is None:
            continue
        cases = []
        if is_standard(fact.concept, "dei", "EntityCommonStockSharesOutstanding"):
            if context.period_type == "instant" and when < end:
                cases.append(("17", "Cover-page shares are dated before the reporting period end."))
        if when <= end:
            if any(
                is_standard(axis, "us-gaap", "SubsequentEventTypeAxis")
                for _, axis, _ in context.dimensions
            ):
                cases.append(("48", "The subsequent-event context ends on or before period end."))
            if any(
                is_standard(axis, "srt", "StatementScenarioAxis")
                and is_standard(member, "srt", "ScenarioForecastMember")
                for _, axis, member in context.dimensions
            ):
                cases.append(("49", "The scenario context ends on or before period end."))
        for suffix, message in cases:
            findings.append(
                Finding(
                    f"DQC.US.0005.{suffix}",
                    VERSION,
                    fact.concept,
                    filing.labels.get(fact.concept, local_name(fact.concept)),
                    fact.context_id,
                    fact.unit_id,
                    fact.id,
                    fact.line,
                    when.isoformat(),
                    end.isoformat(),
                    (when - end).days,
                    None,
                    message,
                )
            )
    return findings
