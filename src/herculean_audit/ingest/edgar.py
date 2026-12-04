"""Fetch public periodic reports from official EDGAR endpoints."""

import json
import re
from collections.abc import Callable
from pathlib import PurePosixPath
from time import sleep

import httpx

from herculean_audit.store.model import FilingMetadata
from herculean_audit.xbrl.source import MAX_DOCUMENT_BYTES, Source, related_linkbases

from .pacing import EDGAR_PACER, RequestPacer

DATA = "https://data.sec.gov"
WWW = "https://www.sec.gov"
DOC_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
ACCESSION = re.compile(r"\d{10}-\d{2}-\d{6}\Z")
FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A"}


class EdgarError(RuntimeError):
    """An EDGAR response was unavailable or could not be safely interpreted."""


class EdgarClient:
    """Use one named HTTP client with request pacing and bounded transient retries."""

    def __init__(
        self,
        user_agent: str,
        client: httpx.Client,
        *,
        pacer: RequestPacer = EDGAR_PACER,
        log: Callable[[str, int | None, int, str | None], None] | None = None,
        wait=sleep,
    ):
        if len(user_agent.strip()) < 8 or "@" not in user_agent:
            raise ValueError("Set HERCULEAN_SEC_USER_AGENT to your project name and contact email")
        self.user_agent = user_agent
        self._client = client
        self._pacer = pacer
        self._log = log
        self._wait = wait

    def _record(self, url: str, status: int | None, size: int, error: str | None) -> None:
        if self._log:
            self._log(url, status, size, error)

    def _get(self, url: str, *, optional: bool = False) -> bytes | None:
        for attempt in range(4):
            self._pacer.acquire()
            retry_after = 0
            try:
                with self._client.stream(
                    "GET", url, headers={"User-Agent": self.user_agent}, follow_redirects=False
                ) as response:
                    status = response.status_code
                    if status == 404 and optional:
                        self._record(url, status, 0, None)
                        return None
                    if status == 200:
                        body = bytearray()
                        for chunk in response.iter_bytes():
                            body.extend(chunk)
                            if len(body) > MAX_DOCUMENT_BYTES:
                                self._record(url, status, len(body), "Response exceeds size limit")
                                raise EdgarError("EDGAR response exceeds the configured limit")
                        self._record(url, status, len(body), None)
                        return bytes(body)
                    error = f"HTTP {status}"
                    self._record(url, status, 0, error)
                    if status != 429 and status < 500:
                        raise EdgarError(f"EDGAR returned {error} for {url}")
                    header = response.headers.get("Retry-After", "")
                    if header.isascii() and header.isdigit() and len(header) <= 6:
                        retry_after = int(header)
                    if retry_after > 30:
                        raise EdgarError(f"EDGAR asked clients to retry in {retry_after} seconds")
            except httpx.TransportError as exc:
                error = type(exc).__name__
                self._record(url, None, 0, error)
            if attempt < 3:
                self._wait(max(retry_after, 0.5 * 2**attempt))
        raise EdgarError(f"EDGAR request failed after four attempts: {error}")

    def _json(self, url: str) -> dict:
        try:
            result = json.loads(self._get(url))
        except (UnicodeError, ValueError) as exc:
            raise EdgarError(f"EDGAR returned invalid JSON for {url}") from exc
        if not isinstance(result, dict):
            raise EdgarError(f"EDGAR returned an invalid JSON object for {url}")
        return result

    @staticmethod
    def _cik(value: str) -> str:
        if not re.fullmatch(r"\d{1,10}", value, re.ASCII) or int(value) == 0:
            raise ValueError("CIK must contain one to ten decimal digits")
        return value.zfill(10)

    def company_facts(self, cik: str) -> dict:
        """Fetch SEC-normalized fact data for independently checking a public example."""
        return self._json(f"{DATA}/api/xbrl/companyfacts/CIK{self._cik(cik)}.json")

    def _filing_row(self, cik: str, form: str, period_end: str) -> tuple[str | None, dict]:
        company = self._json(f"{DATA}/submissions/CIK{cik}.json")
        filings = company.get("filings", {})
        chunks = [filings.get("recent", {})]
        for entry in filings.get("files", []):
            name = entry.get("name", "")
            if DOC_NAME.fullmatch(name):
                chunks.append(name)
        for chunk in chunks:
            table = self._json(f"{DATA}/submissions/{chunk}") if isinstance(chunk, str) else chunk
            fields = ("accessionNumber", "form", "reportDate", "filingDate", "primaryDocument")
            if not all(isinstance(table.get(field), list) for field in fields):
                raise EdgarError("EDGAR submissions response lacks expected filing columns")
            for values in zip(*(table[field] for field in fields), strict=True):
                row = dict(zip(fields, values, strict=True))
                if row["form"] == form and row["reportDate"] == period_end:
                    tickers = company.get("tickers", [])
                    return tickers[0] if tickers else None, row
        raise EdgarError(f"No {form} for CIK {cik} on {period_end}")

    def fetch_filing(self, cik: str, form: str, period_end: str) -> tuple[Source, FilingMetadata]:
        """Resolve a periodic submission and fetch the instance plus available linkbases."""
        cik = self._cik(cik)
        if form not in FORMS:
            raise ValueError("Supported forms are 10-K, 10-Q, and their amendments")
        ticker, row = self._filing_row(cik, form, period_end)
        accession, document = row["accessionNumber"], row["primaryDocument"]
        if not ACCESSION.fullmatch(accession) or not DOC_NAME.fullmatch(document):
            raise EdgarError("Unexpected accession or document name")
        archive = f"{WWW}/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}"
        prefix = PurePosixPath(document).stem
        manifest = self._json(f"{archive}/index.json").get("directory", {}).get("item", [])
        names = {
            name
            for item in manifest
            if isinstance(item, dict)
            and isinstance(name := item.get("name"), str)
            and DOC_NAME.fullmatch(name)
        }
        instance_name = f"{prefix}_htm.xml"
        if instance_name not in names:
            examples = ", ".join(sorted(names)[:5]) or "no usable filenames"
            raise EdgarError(
                f"Expected extracted instance {instance_name} for {accession}. "
                f"First manifest filenames: {examples}"
            )
        instance = self._get(f"{archive}/{instance_name}")
        schemas = {
            name: self._get(f"{archive}/{name}") for name in sorted(names) if name.endswith(".xsd")
        }
        linkbases = {
            kind: self._get(f"{archive}/{name}")
            for kind, name in related_linkbases(instance_name, instance, names).items()
        }
        return Source(instance, schemas, linkbases), FilingMetadata(
            filing_id=accession,
            accession=accession,
            ticker=ticker,
            cik=cik,
            form=form,
            period_end=period_end,
            filed_date=row["filingDate"],
            source_url=f"{archive}/{document}",
            kind="edgar",
        )
