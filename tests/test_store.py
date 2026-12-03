from dataclasses import replace

import pytest

from herculean_audit.store.database import AuditStore
from herculean_audit.store.model import FilingConflict, FilingMetadata


def test_idempotent_registration_and_persistent_cache(tmp_path, balance_source):
    path = tmp_path / "audit.duckdb"
    store = AuditStore(path)
    filing = FilingMetadata("example", accession="0000000001-23-000001")
    assert store.register(balance_source, filing)
    assert not store.register(balance_source, filing)
    first = store.run(filing.filing_id)
    assert not first["cached"]
    store.close()

    store = AuditStore(path)
    second = store.run(balance_source.fingerprint)
    assert second["cached"]
    assert first["findings"] == second["findings"]
    assert first["run_id"] != second["run_id"]
    assert store.run_record(first["run_id"])["findings_count"] == 1
    assert store.counts() == {
        "filings": 1,
        "facts": 3,
        "audit_results": 1,
        "audit_runs": 2,
        "ingest_log": 0,
    }
    store.close()


def test_original_and_amendment_are_distinct(tmp_path, balance_source):
    store = AuditStore(tmp_path / "audit.duckdb")
    original = FilingMetadata("original", accession="0000000001-23-000001", form="10-K")
    amendment = FilingMetadata("amendment", accession="0000000001-23-000002", form="10-K/A")
    revised = replace(
        balance_source, instance=balance_source.instance.replace(b"1234000", b"1230000")
    )
    assert store.register(balance_source, original)
    assert store.register(revised, amendment)
    assert store.run("original")["summary"]["failed"] == 1
    assert store.run("amendment")["summary"]["passed"] == 1
    with pytest.raises(FilingConflict):
        store.register(revised, original)
    assert len(store.filings(20, 0)) == 2
    store.close()


def test_different_linkbase_produces_different_audit_result(tmp_path, balance_source):
    store = AuditStore(tmp_path / "audit.duckdb")
    source_without_linkbase = replace(balance_source, linkbases={})
    assert store.register(balance_source, FilingMetadata("with"))
    assert store.register(source_without_linkbase, FilingMetadata("without"))
    assert store.run("with")["findings"]
    assert not store.run("without")["findings"]
    assert store.run("without")["issues"] == ["No calculation linkbase supplied"]
    store.close()
