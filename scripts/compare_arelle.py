"""Compare parsed fact values and references with Arelle for local filing folders."""

import argparse
import json
from collections import Counter
from pathlib import Path

from arelle import Cntlr, PackageManager

from herculean_audit.xbrl.source import load_source, parse_source


def expected_facts(controller: Cntlr.Cntlr, instance: Path) -> tuple[Counter, list[str]]:
    """Load reference facts and disclose errors from taxonomy discovery."""
    model = controller.modelManager.load(str(instance.resolve()))
    try:
        if model.modelDocument is None:
            return Counter(), ["no_reference_document"]
        records = Counter(
            (
                fact.qname.clarkNotation,
                fact.contextID,
                fact.unitID,
                fact.value.strip(),
                fact.isNil,
            )
            for fact in model.facts
            if fact.contextID is not None
        )
        return records, sorted({str(error) for error in model.errors})
    finally:
        model.close()


def compare(controller: Cntlr.Cntlr, folder: Path) -> dict:
    """Preserve duplicates and distinguish partial references from disagreements."""
    source = load_source(folder)
    filing = parse_source(source, folder.name)
    actual = Counter((f.concept, f.context_id, f.unit_id, f.raw_value, f.nil) for f in filing.facts)
    expected, errors = expected_facts(controller, folder / source.instance_name)
    return {
        "filing": folder.name,
        "reference_load_errors": errors,
        "matched": (actual & expected).total(),
        "reference_only": (expected - actual).total(),
        "engine_only": (actual - expected).total(),
    }


def main() -> None:
    """Report multiset matches, preserving duplicates and the distinct disagreement counts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--taxonomy-package", type=Path, action="append", default=[])
    parser.add_argument("--taxonomy-cache", type=Path, help="Use an existing Arelle web cache")
    parser.add_argument("--output", type=Path, help="Write aggregate and per-filing JSON")
    parser.add_argument("--strict", action="store_true", help="Require complete, exact parity")
    args = parser.parse_args()
    controller = Cntlr.Cntlr(logFileName="logToBuffer")
    controller.webCache.workOffline = True
    try:
        PackageManager.init(controller, loadPackagesConfig=False)
        if args.taxonomy_cache:
            if not args.taxonomy_cache.is_dir():
                parser.error(f"Cannot find taxonomy cache {args.taxonomy_cache}")
            controller.webCache.cacheDir = str(args.taxonomy_cache.resolve())
        for package in args.taxonomy_package:
            if not package.is_file() or not PackageManager.addPackage(
                controller, str(package.resolve())
            ):
                parser.error(f"Cannot load taxonomy package {package}")
        PackageManager.rebuildRemappings(controller)
        rows = []
        for folder in args.folders:
            row = compare(controller, folder)
            rows.append(row)
            status = "partial reference" if row["reference_load_errors"] else "loaded reference"
            print(
                f"{folder.name}: {status}, matched={row['matched']} "
                f"missing={row['reference_only']} extra={row['engine_only']}",
                flush=True,
            )
            controller.logHandler.clearLogBuffer()
    finally:
        controller.close()
    comparable = [row for row in rows if not row["reference_load_errors"]]
    summary = {
        "filing_folders": len(rows),
        "reference_loaded": len(comparable),
        "reference_partial": len(rows) - len(comparable),
        "exact_match_filings": sum(
            not (r["reference_only"] or r["engine_only"]) for r in comparable
        ),
        **{
            key: sum(row[key] for row in comparable)
            for key in ("matched", "reference_only", "engine_only")
        },
    }
    print(json.dumps(summary))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({**summary, "filings": rows}, indent=2) + "\n")
    if args.strict and summary["exact_match_filings"] != len(rows):
        parser.exit(1, "Arelle reference was incomplete or facts differed.\n")


if __name__ == "__main__":
    main()
