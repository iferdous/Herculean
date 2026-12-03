"""Command-line entry point for a filing review queue."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from herculean_audit.review.batch import build_review_queue
from herculean_audit.rules.sign import configured_sign_catalog


def _write_report(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=path.parent, prefix=".review-", mode="w", encoding="utf-8", delete=False
    ) as stream:
        temp = Path(stream.name)
        try:
            stream.write(text)
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def main() -> None:
    """Write the whole review queue before returning a status for pipeline use."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+", help="Folders with extracted XBRL")
    parser.add_argument("--output", type=Path, help="Write JSON here instead of stdout")
    args = parser.parse_args()
    try:
        result = build_review_queue(args.folders, configured_sign_catalog())
        text = json.dumps(result, indent=2) + "\n"
        if args.output:
            _write_report(args.output, text)
        else:
            print(text, end="")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")

    counts = result["counts"]
    if counts["invalid"]:
        parser.exit(2)
    if counts["review"] or counts["inconclusive"]:
        parser.exit(1)


if __name__ == "__main__":
    main()
