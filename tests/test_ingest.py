import httpx
import pytest

from herculean_audit.ingest.edgar import EdgarClient, EdgarError
from herculean_audit.ingest.pacing import RequestPacer

ABOUT = "Herculean tests tests@example.invalid"


def test_pacer_has_no_initial_burst():
    times = [0.0]
    pacer = RequestPacer(
        clock=lambda: times[-1], wait=lambda delay: times.append(times[-1] + delay)
    )
    for _ in range(4):
        pacer.acquire()
    assert times == pytest.approx([0.0, 0.2, 0.4, 0.6])


def test_403_not_retried():
    events = []
    transport = httpx.MockTransport(lambda _: httpx.Response(403))
    with httpx.Client(transport=transport) as http:
        client = EdgarClient(ABOUT, http, log=lambda *event: events.append(event))
        with pytest.raises(EdgarError, match="403"):
            client.company_facts("1")
    assert len(events) == 1
    assert events[0][1] == 403


@pytest.mark.parametrize("primary", ["demo", "quarterly-report-amendment"])
def test_resolves_and_downloads_expected_periodic_documents(balance_source, primary):
    def handler(request):
        assert request.headers["User-Agent"] == ABOUT
        path = request.url.path
        if path.startswith("/submissions"):
            return httpx.Response(
                200,
                json={
                    "tickers": ["DEMO"],
                    "filings": {
                        "recent": {
                            "accessionNumber": ["0000000001-23-000001"],
                            "form": ["10-K"],
                            "reportDate": ["2023-09-30"],
                            "filingDate": ["2023-11-01"],
                            "primaryDocument": [f"{primary}.htm"],
                        }
                    },
                },
            )
        if path.endswith("/index.json"):
            return httpx.Response(
                200,
                json={
                    "directory": {
                        "item": [
                            {"name": f"{primary}_htm.xml"},
                            {"name": "demo.xsd"},
                            {"name": "demo_cal.xml"},
                        ]
                    }
                },
            )
        if path.endswith(f"/{primary}_htm.xml"):
            return httpx.Response(200, content=balance_source.instance)
        if path.endswith("/demo_cal.xml"):
            return httpx.Response(200, content=balance_source.linkbases["cal"])
        if path.endswith("/demo.xsd"):
            return httpx.Response(200, content=balance_source.schemas["demo.xsd"])
        pytest.fail(f"Unexpected request {request.url}")

    with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
        client = EdgarClient(ABOUT, transport, pacer=RequestPacer(interval=0))
        source, metadata = client.fetch_filing("1", "10-K", "2023-09-30")
        assert metadata.kind == "edgar"
        assert metadata.ticker == "DEMO"
        assert source.fingerprint == balance_source.fingerprint


def test_transient_failure_uses_retry_after():
    outcomes = iter(
        [httpx.Response(429, headers={"Retry-After": "2"}), httpx.Response(200, json={})]
    )
    waits = []
    with httpx.Client(transport=httpx.MockTransport(lambda _: next(outcomes))) as transport:
        client = EdgarClient(ABOUT, transport, pacer=RequestPacer(interval=0), wait=waits.append)
        assert client.company_facts("1") == {}
    assert waits == [2]


def test_missing_instance_names_expected_file_and_limited_manifest(monkeypatch):
    def handler(request):
        assert request.url.path.endswith("/index.json")
        names = ["data.xsd", "report.htm", "alternate_htm.xml", "z.zip", "a.xml", "b.xml"]
        return httpx.Response(200, json={"directory": {"item": [{"name": n} for n in names]}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
        client = EdgarClient(ABOUT, transport, pacer=RequestPacer(interval=0))
        monkeypatch.setattr(
            client,
            "_filing_row",
            lambda *_: (
                None,
                {"accessionNumber": "0000000001-23-000001", "primaryDocument": "report.htm"},
            ),
        )
        with pytest.raises(EdgarError) as caught:
            client.fetch_filing("1", "10-K", "2023-09-30")
    assert str(caught.value) == (
        "Expected extracted instance report_htm.xml for 0000000001-23-000001. "
        "First manifest filenames: a.xml, alternate_htm.xml, b.xml, data.xsd, report.htm"
    )
