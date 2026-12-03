from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient

from herculean_audit.api.app import create_app


def bundle_bytes(source, instance_name="demo_htm.xml"):
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr(instance_name, source.instance)
        for name, content in source.schemas.items():
            archive.writestr(name, content)
        for kind, content in source.linkbases.items():
            archive.writestr(f"demo_{kind}.xml", content)
    return data.getvalue()


def test_upload_archive_cache_and_audit_history(tmp_path, balance_source):
    with TestClient(create_app(tmp_path / "audit.duckdb")) as client:
        response = client.post(
            "/audit",
            content=bundle_bytes(balance_source),
            headers={"Content-Type": "application/zip"},
        )
        assert response.status_code == 200, response.text
        fresh = response.json()
        assert fresh["summary"] == {"passed": 0, "failed": 1, "skipped": 0}
        assert fresh["deterministic_cost_usd"] == "0"
        assert not fresh["cached"]
        cached = client.post("/audit", json={"filing_hash": fresh["filing_hash"]}).json()
        assert cached["cached"]
        assert cached["findings"] == fresh["findings"]
        assert cached["run_id"] != fresh["run_id"]
        assert client.get(f"/audit/{cached['run_id']}").json()["cached"]
        assert len(client.get("/filings").json()["items"]) == 1
        graph = client.get(f"/filings/{fresh['filing_id']}/calc-tree").json()
        assert graph["checks"][0]["children"][0]["value"] == "800000"
        assert client.get("/health").json()["store"]["audit_runs"] == 2


def test_plain_instance_explicitly_reports_missing_calculation_linkbase(tmp_path, balance_source):
    with TestClient(create_app(tmp_path / "audit.duckdb")) as client:
        response = client.post(
            "/audit", content=balance_source.instance, headers={"Content-Type": "application/xml"}
        )
        assert response.status_code == 200
        assert response.json()["issues"] == ["No calculation linkbase supplied"]


def test_bad_requests_and_missing_evaluation_have_structured_responses(tmp_path):
    app = create_app(tmp_path / "audit.duckdb", tmp_path / "missing.json")
    with TestClient(app) as client:
        assert client.get("/eval").json()["status"] == "pending"
        assert client.post("/audit", json={}).json()["error"]["code"] == "INVALID_REQUEST"
        missing = client.post("/audit", json={"filing_id": "missing"})
        assert missing.status_code == 404
        assert missing.json()["error"]["code"] == "FILING_NOT_FOUND"
        invalid = client.post(
            "/audit", content=b"<bad", headers={"Content-Type": "application/xml"}
        )
        assert invalid.status_code == 400
        assert invalid.json()["error"]["code"] == "INVALID_XBRL"


def test_request_limit_has_retry_after(tmp_path):
    with TestClient(create_app(tmp_path / "audit.duckdb", requests_per_minute=1)) as client:
        assert client.post("/audit", json={}).status_code == 422
        limited = client.post("/audit", json={})
        assert limited.status_code == 429
        assert limited.headers["Retry-After"] == "60"
        assert client.get("/health").status_code == 200


def test_archive_paths_are_rejected(tmp_path):
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        archive.writestr("../escape_htm.xml", "<x/>")
    with TestClient(create_app(tmp_path / "audit.duckdb")) as client:
        response = client.post(
            "/audit", content=buf.getvalue(), headers={"Content-Type": "application/zip"}
        )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_XBRL"


def test_source_route_returns_the_exact_original_line(tmp_path, balance_source):
    with TestClient(create_app(tmp_path / "audit.duckdb")) as client:
        assert not client.get("/health").json()["paid_explainer_enabled"]
        report = client.post(
            "/audit",
            content=bundle_bytes(balance_source),
            headers={"Content-Type": "application/zip"},
        ).json()
        finding = report["findings"][0]
        path = f"/filings/{report['filing_id']}/source"
        xml = client.get(path, params={"line": finding["line"]}).json()
        line = next(row for row in xml["lines"] if row["line"] == xml["target_line"])
        assert "f-assets" in line["text"]
        assert ">1234000<" in line["text"]
        assert client.get(path, params={"line": 999}).status_code == 404


def test_oversized_upload_is_rejected_before_parsing(tmp_path, monkeypatch):
    from importlib import import_module

    module = import_module("herculean_audit.api.app")
    monkeypatch.setattr(module, "MAX_DOCUMENT_BYTES", 8)
    with TestClient(create_app(tmp_path / "audit.duckdb")) as client:
        response = client.post(
            "/audit",
            content=b"<document/>",
            headers={"Content-Type": "application/xml"},
        )
        assert response.status_code == 413
        assert response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
        assert client.get("/health").json()["store"]["filings"] == 0


def test_amendment_upload_resolves_schema_named_linkbases(tmp_path, balance_source):
    with TestClient(create_app(tmp_path / "audit.duckdb")) as client:
        response = client.post(
            "/audit",
            content=bundle_bytes(balance_source, "quarterly-amendment_htm.xml"),
            headers={"Content-Type": "application/zip"},
        )
        assert response.status_code == 200
        assert response.json()["summary"]["failed"] == 1
