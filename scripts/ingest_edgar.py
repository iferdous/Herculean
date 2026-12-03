"""Fetch one SEC submission and store its locally auditable source documents."""

import argparse
import os
from datetime import date
from pathlib import Path

import httpx

from herculean_audit.ingest.edgar import FORMS, EdgarClient, EdgarError
from herculean_audit.store.database import AuditStore
from herculean_audit.xbrl.xml import XbrlError


def main() -> None:
    """Register a selected submission by CIK, form, and end date."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cik")
    parser.add_argument("form", choices=sorted(FORMS))
    parser.add_argument("period_end", type=date.fromisoformat)
    parser.add_argument("--database", type=Path, default=Path("data/audit.duckdb"))
    args = parser.parse_args()
    store = AuditStore(args.database)
    try:
        with httpx.Client(timeout=20) as transport:
            client = EdgarClient(
                os.getenv("HERCULEAN_SEC_USER_AGENT", ""), transport, log=store.log_ingest
            )
            source, metadata = client.fetch_filing(args.cik, args.form, args.period_end.isoformat())
            inserted = store.register(source, metadata)
            print(f"{metadata.filing_id}: {'inserted' if inserted else 'already present'}")
            print(f"Filing bundle SHA-256: {source.fingerprint}")
    except (EdgarError, XbrlError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    finally:
        store.close()


if __name__ == "__main__":
    main()
