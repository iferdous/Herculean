"""Measure cold upload and warm replay on one explicitly synthetic filing."""

import argparse
import io
import json
import tempfile
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter
from zipfile import ZipFile

from fastapi.testclient import TestClient

from herculean_audit.api.app import create_app

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/synthetic/balance"


def _archive(index: int) -> bytes:
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for path in sorted(FIXTURE.iterdir()):
            content = path.read_bytes()
            if path.name.endswith("_htm.xml"):
                content += f"\n<!-- benchmark sample {index} -->\n".encode()
            archive.writestr(path.name, content)
    return buffer.getvalue()


def _measure(client, **kwargs):
    start = perf_counter()
    response = client.post("/audit", **kwargs)
    elapsed_ms = (perf_counter() - start) * 1000
    response.raise_for_status()
    return response.json(), elapsed_ms


def _stats(values: list[float]) -> dict:
    return {
        "p50_ms": round(median(values), 3),
        "p95_ms": round(quantiles(values, n=100, method="inclusive")[94], 3),
    }


def main() -> None:
    """Report request timing separately for uploads and persistent cache hits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=30)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.iterations < 2:
        parser.error("Use at least two iterations.")
    cold, warm = [], []
    with (
        tempfile.TemporaryDirectory() as directory,
        TestClient(
            create_app(
                Path(directory) / "audit.duckdb",
                requests_per_minute=2 * args.iterations,
            )
        ) as client,
    ):
        for index in range(args.iterations):
            fresh, elapsed = _measure(
                client, content=_archive(index), headers={"Content-Type": "application/zip"}
            )
            cold.append(elapsed)
            cached, elapsed = _measure(client, json={"filing_hash": fresh["filing_hash"]})
            warm.append(elapsed)
            assert not fresh["cached"] and cached["cached"]
            assert fresh["findings"] == cached["findings"]
    result = {
        "fixture": "synthetic balance sheet, 3 facts",
        "requests_per_path": args.iterations,
        "cold_upload": _stats(cold),
        "cached_replay": _stats(warm),
        "cache_hit_rate": len(warm) / (len(cold) + len(warm)),
    }
    rendered = json.dumps(result, indent=2) + "\n"
    print(rendered, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
