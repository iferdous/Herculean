"""Export a small public evidence trace from an authorized audit snapshot."""

import argparse
import json
from pathlib import Path

from herculean_audit import __version__
from herculean_audit.explainer.explain import explain
from herculean_audit.rules.engine import audit
from herculean_audit.xbrl.source import load_source, parse_source


def main() -> None:
    """Export the observed case's calculation failures and preserve full filing counts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/herculean/auditing_env/XBRL"))
    parser.add_argument("--results", type=Path, default=Path("data/eval/latest.json"))
    parser.add_argument("--output", type=Path, default=Path("frontend/src/benchmark-case.json"))
    args = parser.parse_args()
    example = json.loads(args.results.read_text())["calculation_example"]
    if not example:
        parser.error("Evaluate the snapshot before exporting a matched case.")
    folder = args.root / example["filing"]
    source = load_source(folder)
    filing = parse_source(source, folder.name)
    report = audit(filing).to_dict()
    report["checks"] = [check for check in report["checks"] if check["status"] == "failed"]
    report["reporting_periods"] = {
        check["context_id"]: context.end
        if not context.start
        else f"{context.start} to {context.end}"
        for check in report["checks"]
        if (context := filing.contexts[check["context_id"]]).end
    }
    report.update(
        filing_hash=source.fingerprint,
        source_kind="benchmark-evidence",
        source_url=example["source_url"],
        engine_version=__version__,
    )
    args.output.write_text(json.dumps(explain(report), indent=2) + "\n")


if __name__ == "__main__":
    main()
