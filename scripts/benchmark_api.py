"""Measure cold upload and cached replay with local, reproducible filing bundles."""

import argparse
import io
import json
import tempfile
from pathlib import Path
from platform import machine, python_version, system
from statistics import median, quantiles
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi.testclient import TestClient

from herculean_audit.api.app import create_app
from herculean_audit.xbrl.source import load_source, related_linkbases

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/synthetic/balance"


def _archive(folder: Path) -> tuple[str, bytes]:
    source = load_source(folder)
    names = {path.name for path in folder.iterdir() if path.is_file()}
    instance = source.instance_name
    linkbases = related_linkbases(instance, source.instance, names)
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr(instance, source.instance)
        for name, content in source.schemas.items():
            archive.writestr(name, content)
        for kind, name in linkbases.items():
            archive.writestr(name, source.linkbases[kind])
    return source.fingerprint, buffer.getvalue()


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


def _benchmark(folder: Path, iterations: int, directory: Path) -> dict:
    fingerprint, bundle = _archive(folder)
    cold, warm = [], []
    for index in range(iterations):
        database = directory / f"run-{index}.duckdb"
        with TestClient(create_app(database, requests_per_minute=2)) as client:
            fresh, elapsed = _measure(
                client, content=bundle, headers={"Content-Type": "application/zip"}
            )
            cold.append(elapsed)
            cached, elapsed = _measure(client, json={"filing_hash": fingerprint})
            warm.append(elapsed)
            assert fresh["filing_hash"] == fingerprint
            assert not fresh["cached"] and cached["cached"]
            for field in ("findings", "checks", "summary"):
                assert fresh[field] == cached[field]
        database.unlink()
    return {
        "filing": folder.name,
        "bundle_sha256": fingerprint,
        "zip_bytes": len(bundle),
        "facts": fresh["facts_count"],
        "calculation_checks": len(fresh["checks"]),
        "cold_upload": _stats(cold),
        "cached_replay": _stats(warm),
    }


def main() -> None:
    """Report request timing separately for uploads and persistent cache hits."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="*", default=[FIXTURE])
    parser.add_argument("--iterations", type=int, default=10, help="Request pairs per filing")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.iterations < 2:
        parser.error("Use at least two iterations.")
    with tempfile.TemporaryDirectory() as directory:
        profiles = [_benchmark(folder, args.iterations, Path(directory)) for folder in args.folders]
    result = {
        "platform": f"{system()} {machine()}, Python {python_version()}",
        "requests_per_path_per_filing": args.iterations,
        "timed_scope": "sequential TestClient requests after store initialization",
        "profiles": profiles,
    }
    rendered = json.dumps(result, indent=2) + "\n"
    print(rendered, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
