"""Load an authorized local Herculean folder into the DuckDB audit store."""

import argparse
from pathlib import Path
from time import perf_counter

from herculean_audit.store.database import AuditStore
from herculean_audit.store.model import FilingMetadata
from herculean_audit.xbrl.source import load_source
from herculean_audit.xbrl.xml import XbrlError


def main() -> None:
    """Register known instance folders and report success and failure explicitly."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--database", type=Path, default=Path("data/audit.duckdb"))
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.exit(1, "The authorized filing directory is missing.\n")
    folders = [folder for folder in sorted(args.directory.iterdir()) if folder.is_dir()]
    if not folders:
        parser.exit(1, "No filing folders found.\n")
    store = AuditStore(args.database)
    failures = 0
    try:
        for folder in folders:
            started = perf_counter()
            try:
                new = store.register(
                    load_source(folder), FilingMetadata(folder.name, kind="herculean")
                )
                status = "inserted" if new else "already present"
                print(f"{folder.name} | {status} | {perf_counter() - started:.3f}s")
            except (XbrlError, OSError, ValueError) as exc:
                failures += 1
                print(f"{folder.name} | {exc}")
    finally:
        print(store.counts())
        store.close()
    if failures:
        parser.exit(1, f"Failed to register {failures}/{len(folders)} filings.\n")


if __name__ == "__main__":
    main()
