"""Compare parsed fact values and references with Arelle for local filing folders."""

import argparse
from collections import Counter
from pathlib import Path

from arelle import Cntlr

from herculean_audit.xbrl.source import load_source, parse_source


def expected_facts(instance: Path) -> Counter:
    """Load one instance through the independent processor with networking disabled."""
    controller = Cntlr.Cntlr(logFileName="logToBuffer")
    controller.webCache.workOffline = True
    try:
        model = controller.modelManager.load(str(instance.resolve()))
        try:
            if model.modelDocument is None:
                raise ValueError(f"Arelle could not load {instance.name}")
            return Counter(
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
        finally:
            model.close()
    finally:
        controller.close()


def main() -> None:
    """Report multiset matches, preserving duplicates and the distinct disagreement counts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    args = parser.parse_args()
    total_match = total_reference = total_extra = 0
    for folder in args.folders:
        source = load_source(folder)
        filing = parse_source(source, folder.name)
        actual = Counter(
            (f.concept, f.context_id, f.unit_id, f.raw_value, f.nil) for f in filing.facts
        )
        expected = expected_facts(folder / source.instance_name)
        matches = (actual & expected).total()
        extra = (actual - expected).total()
        missing = (expected - actual).total()
        print(f"{folder.name}: matched={matches} missing={missing} extra={extra}")
        total_match += matches
        total_extra += extra
        total_reference += expected.total()
    print(f"Matched {total_match}/{total_reference} reference records, {total_extra} extras")


if __name__ == "__main__":
    main()
