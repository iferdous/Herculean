"""Fetch and verify the public US-GAAP 2023 DQC negative-value concept list."""

import argparse
from pathlib import Path

import httpx

from herculean_audit.rules.sign import CATALOG_SHA256, CATALOG_URL, parse_sign_catalog


def main() -> None:
    """Verify the pinned release before writing the opt-in local rule catalog."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("data/rules/dqc-us-0015-usgaap-2023.csv")
    )
    args = parser.parse_args()
    response = httpx.get(CATALOG_URL, timeout=20)
    response.raise_for_status()
    catalog = parse_sign_catalog(response.content, CATALOG_SHA256)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(response.content)
    print(f"Verified {len(catalog.rules)} concept IDs, SHA-256 {catalog.sha256}")
    print(f"Set HERCULEAN_SIGN_CATALOG={args.output} to enable the scoped check.")


if __name__ == "__main__":
    main()
