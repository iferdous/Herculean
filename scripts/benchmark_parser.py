"""Measure parsing and auditing on user-supplied extracted XBRL folders."""

import argparse
import json
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter

from herculean_audit.rules.engine import audit
from herculean_audit.rules.sign import configured_sign_catalog
from herculean_audit.xbrl.source import load_source, parse_source


def _timing(samples: list[float]) -> dict:
    p95 = quantiles(samples, n=100, method="inclusive")[94] if len(samples) > 1 else samples[0]
    return {"median_ms": round(median(samples), 3), "p95_ms": round(p95, 3)}


def main() -> None:
    """Collect comparable filing-level counts and timings, recording parse failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    folders = sorted(p for p in args.directory.iterdir() if p.is_dir())
    if not folders:
        parser.error("Select a directory containing filing folders.")
    catalog = configured_sign_catalog()
    rows = []
    crashes = []
    for folder in folders:
        try:
            source = load_source(folder)
            start = perf_counter()
            filing = parse_source(source, folder.name)
            parsed = perf_counter()
            result = audit(filing, catalog).to_dict()
            elapsed = perf_counter()
            rows.append(
                {
                    "filing": folder.name,
                    "parse_ms": (parsed - start) * 1000,
                    "audit_ms": (elapsed - parsed) * 1000,
                    "facts": result["facts_count"],
                    "contexts": result["context_count"],
                    "checks": result["summary"],
                    "coverage_notes": len(result["issues"]),
                }
            )
        except Exception as exc:
            crashes.append(
                {"filing": folder.name, "error": type(exc).__name__, "message": str(exc)}
            )
    output = {"filings": len(folders), "parsed": len(rows), "crashes": crashes, "by_filing": rows}
    if rows:
        output["parse_time"] = _timing([row["parse_ms"] for row in rows])
        output["audit_time"] = _timing([row["audit_ms"] for row in rows])
    payload = json.dumps(output, indent=2) + "\n"
    print(payload, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    if crashes:
        parser.exit(1, f"{len(crashes)} filing folders could not be processed.\n")


if __name__ == "__main__":
    main()
