"""Download the authorized, pinned Herculean audit corpus to local data storage."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from huggingface_hub import get_token, snapshot_download
from huggingface_hub.errors import GatedRepoError, HfHubHTTPError

REPOSITORY = "TheFinAI/Herculean"
REVISION = "16b87963c31c4ba02b60efd27efdcc824b8cee01"
ACCESS_PAGE = f"https://huggingface.co/datasets/{REPOSITORY}"
AUDIT_FILES = ["auditing_env/XBRL/**", "auditing_env/US_GAAP_Taxonomy/**"]


def corpus_manifest(folder: Path, revision: str) -> dict:
    """Verify the audit layout and identify the precise local label file."""
    xbrl = folder / "auditing_env" / "XBRL"
    taxonomy = folder / "auditing_env" / "US_GAAP_Taxonomy"
    labels = xbrl / "mathematical_reasoning.csv"
    if not labels.is_file() or not taxonomy.is_dir():
        raise ValueError("Authorized audit CSV or taxonomy files are missing from the snapshot.")
    filing_dirs = sorted(path for path in xbrl.iterdir() if path.is_dir())
    instances = {path.name: len(list(path.glob("*_htm.xml"))) for path in filing_dirs}
    if not instances:
        raise ValueError("No filing folders were found.")
    return {
        "repository": REPOSITORY,
        "revision": revision,
        "filing_folders": len(filing_dirs),
        "filings_with_one_instance": sum(count == 1 for count in instances.values()),
        "missing_or_ambiguous_instances": [name for name, count in instances.items() if count != 1],
        "taxonomy_directories": [p.name for p in sorted(taxonomy.iterdir()) if p.is_dir()],
        "label_file_sha256": sha256(labels.read_bytes()).hexdigest(),
    }


def main() -> None:
    """Use an existing Hugging Face login, then verify the resulting local snapshot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/herculean"))
    parser.add_argument("--revision", default=REVISION)
    args = parser.parse_args()
    if not get_token():
        parser.exit(
            1,
            f"Approve dataset access at {ACCESS_PAGE} in your Hugging Face account. "
            "Then authenticate locally with a read-only token using hf auth login.\n",
        )
    try:
        snapshot_download(
            REPOSITORY,
            repo_type="dataset",
            revision=args.revision,
            token=True,
            allow_patterns=AUDIT_FILES,
            local_dir=args.output,
            max_workers=4,
        )
        manifest = corpus_manifest(args.output, args.revision)
    except GatedRepoError:
        parser.exit(
            1, f"The active Hugging Face account lacks dataset access. Visit {ACCESS_PAGE}.\n"
        )
    except HfHubHTTPError as exc:
        response = exc.response
        code = response.status_code if response is not None else "unknown"
        parser.exit(1, f"Hugging Face download failed with HTTP {code}.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    payload = json.dumps(manifest, indent=2) + "\n"
    (args.output / "audit-manifest.json").write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
