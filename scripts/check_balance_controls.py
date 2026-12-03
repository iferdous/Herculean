"""Exercise one balance identity on fixed SEC filings and paired asset mutations."""

import argparse
import json
import os
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import httpx

from herculean_audit.calcgraph.walk import numeric_groups, select_numeric
from herculean_audit.ingest.edgar import EdgarClient
from herculean_audit.rules.balance import balance_findings
from herculean_audit.rules.disclosure import USD
from herculean_audit.rules.taxonomy import is_standard
from herculean_audit.xbrl.model import Filing
from herculean_audit.xbrl.source import parse_source

CONTROLS = (
    ("AAPL", "320193", "2023-09-30", "0000320193-23-000106"),
    ("MSFT", "789019", "2023-06-30", "0000950170-23-035122"),
    ("JPM", "19617", "2023-12-31", "0000019617-24-000225"),
    ("F", "37996", "2023-12-31", "0000037996-24-000009"),
    ("DAL", "27904", "2023-12-31", "0000027904-24-000003"),
    ("WMT", "104169", "2023-01-31", "0000104169-23-000020"),
    ("GOOGL", "1652044", "2023-12-31", "0001652044-24-000022"),
    ("COST", "909832", "2023-09-03", "0000909832-23-000042"),
)
ASSETS = "Assets"
COMBINED = "LiabilitiesAndStockholdersEquity"
RULE = "DQC.US.0004.16"
MUTATION = Decimal("10000000")


def _published_amount(company: dict, concept: str, accession: str, end: str) -> Decimal:
    entries = company["facts"]["us-gaap"][concept]["units"]["USD"]
    values = {
        Decimal(str(entry["val"]))
        for entry in entries
        if entry["accn"] == accession and entry["end"] == end and "start" not in entry
    }
    if len(values) != 1:
        raise ValueError(f"Expected one SEC Company Facts amount for {accession} {concept}")
    return values.pop()


def _balance_groups(filing: Filing, cik: str, end: str) -> dict:
    groups = {}
    for concept, contexts in numeric_groups(filing).items():
        tag = next(
            (name for name in (ASSETS, COMBINED) if is_standard(concept, "us-gaap", name)), None
        )
        if not tag:
            continue
        for (context, unit), facts in contexts.items():
            _, entity, period, _, date, dimensions, extra = context
            if (
                entity.lstrip("0") == cik
                and period == "instant"
                and date == end
                and not dimensions
                and not extra
                and unit == ((USD,), ())
            ):
                groups.setdefault(context, {}).setdefault(tag, []).extend(facts)
    eligible = [group for group in groups.values() if group.keys() == {ASSETS, COMBINED}]
    if len(eligible) != 1:
        raise ValueError(f"Expected one consolidated USD balance context for {cik} on {end}")
    return eligible[0]


def _control(client: EdgarClient, ticker: str, cik: str, end: str, accession: str) -> dict:
    company = client.company_facts(cik)
    assets = _published_amount(company, ASSETS, accession, end)
    combined = _published_amount(company, COMBINED, accession, end)
    if assets != combined:
        raise ValueError(f"SEC Company Facts does not corroborate the {ticker} control")

    source, metadata = client.fetch_filing(cik, "10-K", end)
    if metadata.accession != accession:
        raise ValueError(f"Expected original accession {accession} for {ticker}")
    filing = parse_source(source, accession)
    groups = _balance_groups(filing, cik, end)
    for name in (ASSETS, COMBINED):
        selected = select_numeric(groups[name])
        if not selected or selected.fact.value != assets:
            raise ValueError(f"Raw instance does not corroborate {ticker} {name}")

    context_ids = {fact.context_id for fact in groups[ASSETS]}
    clean_flags = [
        flag
        for flag in balance_findings(filing)
        if flag.rule_id == RULE and flag.context_id in context_ids
    ]
    original_assets = set(groups[ASSETS])
    changed = replace(
        filing,
        facts=tuple(
            replace(fact, value=fact.value + MUTATION, raw_value=str(fact.value + MUTATION))
            if fact in original_assets
            else fact
            for fact in filing.facts
        ),
    )
    seeded_flags = [
        flag
        for flag in balance_findings(changed)
        if flag.rule_id == RULE and flag.context_id in context_ids and flag.difference == MUTATION
    ]
    return {
        "ticker": ticker,
        "period_end": end,
        "accession": accession,
        "filing_url": metadata.source_url,
        "company_facts_url": f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik.zfill(10)}.json",
        "bundle_sha256": source.fingerprint,
        "published_total_usd": str(assets),
        "assets_lines": sorted(fact.line for fact in groups[ASSETS]),
        "combined_lines": sorted(fact.line for fact in groups[COMBINED]),
        "unchanged_flag_count": len(clean_flags),
        "mutated_matching_flag_count": len(seeded_flags),
    }


def main() -> None:
    """Write a report before returning nonzero when an expected decision fails."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/eval/balance-controls.json"))
    args = parser.parse_args()
    with httpx.Client(timeout=20) as transport:
        client = EdgarClient(os.getenv("HERCULEAN_SEC_USER_AGENT", ""), transport)
        results = [_control(client, *case) for case in CONTROLS]
    report = {
        "rule": RULE,
        "scope": "one consolidated, current-year USD balance identity per accession",
        "mutated_assets_delta_usd": str(MUTATION),
        "unchanged_passed": sum(case["unchanged_flag_count"] == 0 for case in results),
        "mutations_detected": sum(case["mutated_matching_flag_count"] == 1 for case in results),
        "cases": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Reviewed {len(results)} controls and {len(results)} paired mutations: {args.output}")
    if not report["unchanged_passed"] == report["mutations_detected"] == len(results):
        parser.exit(1, "A control decision differed from its expected result.\n")


if __name__ == "__main__":
    main()
