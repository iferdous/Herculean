"""Serve local audits, versioned reports, and evaluation status with FastAPI."""

import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from herculean_audit import __version__
from herculean_audit.explainer.budget import BudgetLedger
from herculean_audit.explainer.explain import explain
from herculean_audit.explainer.openai_provider import OpenAISelector
from herculean_audit.store.database import AuditStore
from herculean_audit.store.model import FilingConflict, FilingMetadata, MissingFiling
from herculean_audit.xbrl.source import MAX_DOCUMENT_BYTES
from herculean_audit.xbrl.xml import XbrlError

from .limits import AuditRateLimit
from .schema import AuditRequest
from .uploads import MEDIA_TYPES, decode_upload

LOGGER = logging.getLogger(__name__)


class ApiError(RuntimeError):
    """An expected request failure with a stable public code and message."""

    def __init__(self, status: int, code: str, message: str, headers: dict | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.headers = headers


def _error(status: int, code: str, message: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": code, "message": message}}, status_code=status, headers=headers
    )


async def _read_body(request: Request, limit: int) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise ApiError(413, "PAYLOAD_TOO_LARGE", f"Request exceeds {limit} bytes.")
        body.extend(chunk)
    return bytes(body)


def _register_upload(store: AuditStore, data: bytes, media_type: str) -> dict:
    source = decode_upload(data, media_type)
    identity = f"upload-{source.fingerprint}"
    store.register(source, FilingMetadata(identity, kind="upload"))
    return store.run(identity)


def create_app(
    database: Path | None = None, eval_path: Path | None = None, requests_per_minute: int = 10
) -> FastAPI:
    """Create an app with one process-local writer and a bounded audit endpoint."""
    database = database or Path(os.getenv("HERCULEAN_DATABASE", "data/audit.duckdb"))
    eval_path = eval_path or Path(os.getenv("HERCULEAN_EVAL", "data/eval/latest.json"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.limiter = AuditRateLimit(requests=requests_per_minute)
        app.state.selector = OpenAISelector.from_environment()
        app.state.ledger = (
            await run_in_threadpool(BudgetLedger, database.with_name("budget.sqlite"))
            if app.state.selector
            else None
        )
        app.state.store = await run_in_threadpool(AuditStore, database)
        try:
            yield
        finally:
            await run_in_threadpool(app.state.store.close)

    app = FastAPI(title="Herculean Audit", version=__version__, lifespan=lifespan)

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError):
        return _error(exc.status, exc.code, str(exc), exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, __: RequestValidationError):
        return _error(422, "INVALID_REQUEST", "One or more request parameters are invalid.")

    @app.exception_handler(MissingFiling)
    async def missing_error(_: Request, __: MissingFiling):
        return _error(404, "FILING_NOT_FOUND", "The filing or audit run was not found.")

    @app.exception_handler(FilingConflict)
    async def conflict_error(_: Request, exc: FilingConflict):
        return _error(409, "FILING_CONFLICT", str(exc))

    @app.exception_handler(XbrlError)
    async def xbrl_error(_: Request, exc: XbrlError):
        return _error(400, "INVALID_XBRL", str(exc))

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        LOGGER.error("Audit API failure for %s", request.url.path, exc_info=exc)
        return _error(500, "INTERNAL", "The audit service encountered an internal error.")

    @app.get("/health")
    def health(request: Request):
        return {
            "engine_version": __version__,
            "rule_versions": request.app.state.store.rule_versions,
            "store": request.app.state.store.counts(),
            "paid_explainer_enabled": request.app.state.selector is not None,
        }

    @app.post(
        "/audit",
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {"schema": AuditRequest.model_json_schema()},
                    "application/xml": {"schema": {"type": "string", "format": "binary"}},
                    "application/zip": {"schema": {"type": "string", "format": "binary"}},
                },
            }
        },
    )
    async def audit_request(request: Request):
        address = request.client.host if request.client else "unknown"
        limiter = request.app.state.limiter
        if not limiter.admit(address):
            raise ApiError(
                429,
                "RATE_LIMITED",
                "Audit request limit reached.",
                {"Retry-After": str(limiter.seconds)},
            )
        media_type = request.headers.get("content-type", "").partition(";")[0].lower()
        store = request.app.state.store
        requested = False
        if media_type == "application/json":
            body = await _read_body(request, 4096)
            try:
                payload = AuditRequest.model_validate_json(body)
            except ValidationError as exc:
                raise ApiError(
                    422, "INVALID_REQUEST", "Provide one filing_id or filing_hash."
                ) from exc
            result = await run_in_threadpool(store.run, payload.identity)
            requested = payload.explain
        elif media_type in MEDIA_TYPES:
            body = await _read_body(request, MAX_DOCUMENT_BYTES)
            result = await run_in_threadpool(_register_upload, store, body, media_type)
        else:
            raise ApiError(
                415, "UNSUPPORTED_MEDIA_TYPE", "Upload extracted XML or a flat XBRL ZIP."
            )
        LOGGER.info(
            "audit run=%s cached=%s latency_ms=%.2f usd=0",
            result["run_id"],
            result["cached"],
            result["latency_ms"],
        )
        return await run_in_threadpool(
            explain,
            result,
            requested=requested,
            selector=request.app.state.selector,
            ledger=request.app.state.ledger,
        )

    @app.get("/filings")
    def filings(
        request: Request, limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0)
    ):
        return {
            "items": request.app.state.store.filings(limit, offset),
            "limit": limit,
            "offset": offset,
        }

    @app.get("/filings/{filing_id}")
    def filing(request: Request, filing_id: str):
        store = request.app.state.store
        return {"filing": store.filing(filing_id), "report": store.latest_report(filing_id)}

    @app.get("/filings/{filing_id}/calc-tree")
    def calculation_tree(request: Request, filing_id: str):
        report = request.app.state.store.latest_report(filing_id)
        return {"filing_id": filing_id, "checks": report["checks"] if report else []}

    @app.get("/filings/{filing_id}/source")
    def source_excerpt(request: Request, filing_id: str, line: int = Query(..., ge=1)):
        excerpt = request.app.state.store.source_excerpt(filing_id, line)
        if not excerpt:
            raise ApiError(404, "SOURCE_LINE_NOT_FOUND", "The XML line is not in this instance.")
        return {"filing_id": filing_id, "target_line": line, "lines": excerpt}

    @app.get("/audit/{run_id}")
    def audit_run(request: Request, run_id: str):
        return request.app.state.store.run_record(run_id)

    @app.get("/eval")
    def evaluation():
        try:
            results = json.loads(eval_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"status": "pending", "reason": "Authorized benchmark evaluation pending."}
        return {"status": "measured", "results": results}

    return app


app = create_app()
