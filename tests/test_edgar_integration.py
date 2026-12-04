"""Opt-in end-to-end checks against original SEC filing bundles."""

import os
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient

from herculean_audit.api.app import create_app
from herculean_audit.ingest.edgar import EdgarClient
from herculean_audit.rules.taxonomy import local_name
from herculean_audit.store.database import AuditStore


@pytest.mark.integration
@pytest.mark.parametrize(
    ("cik", "period", "accession", "concept", "facts", "reported", "computed", "gap", "tolerance"),
    [
        (
            "1544400",
            "2023-10-31",
            "0001477932-24-000456",
            "NetCashProvidedByUsedInOperatingActivities",
            178,
            "-17507",
            "17819",
            "35326",
            "1.50",
        ),
        (
            "4904",
            "2021-12-31",
            "0000004904-22-000024",
            "LongTermDebt",
            14166,
            "33454500000",
            "66909000000",
            "33454500000",
            "500000",
        ),
    ],
    ids=("nfiniti-cash-flow", "aep-long-term-debt"),
)
def test_live_filing_audit(
    tmp_path, cik, period, accession, concept, facts, reported, computed, gap, tolerance
):
    user_agent = os.environ.get("HERCULEAN_SEC_USER_AGENT")
    if not user_agent:
        pytest.skip("Set HERCULEAN_SEC_USER_AGENT to run the live EDGAR integration")
    database = tmp_path / "live-edgar.duckdb"
    store = AuditStore(database)
    try:
        with httpx.Client(timeout=20) as transport:
            edgar = EdgarClient(user_agent, transport, log=store.log_ingest)
            source, metadata = edgar.fetch_filing(cik, "10-K", period)
        assert metadata.accession == accession
        assert store.register(source, metadata)
        assert not store.register(source, metadata)
    finally:
        store.close()

    with TestClient(create_app(database)) as client:
        response = client.post("/audit", json={"filing_id": metadata.filing_id})
        assert response.status_code == 200, response.text
        report = response.json()
        assert report["filing_hash"] == source.fingerprint
        assert report["facts_count"] == facts
        assert report["cached"] is False
        (finding,) = [
            item
            for item in report["findings"]
            if item["rule_id"] == "CALC_SUM"
            and local_name(item["concept"]) == concept
            and Decimal(item["reported"]) == Decimal(reported)
            and Decimal(item["expected"]) == Decimal(computed)
        ]
        assert abs(Decimal(finding["difference"])) == Decimal(gap)
        assert Decimal(finding["tolerance"]) == Decimal(tolerance)
        rerun = client.post("/audit", json={"filing_id": metadata.filing_id})
        assert rerun.status_code == 200
        assert rerun.json()["cached"] is True
        assert rerun.json()["findings"] == report["findings"]
