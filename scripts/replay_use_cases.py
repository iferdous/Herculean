"""Replay reconstructed public disclosures with the same extracted-instance parser."""

import argparse
import json
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from lxml import etree

from herculean_audit.rules.disclosure import SHARES, USD, Disclosure, check_disclosure
from herculean_audit.xbrl.source import Source, parse_source

ROOT = Path(__file__).resolve().parents[1]
INSTANCE_NS = "http://www.xbrl.org/2003/instance"
CURRENCY_NS = "http://www.xbrl.org/2003/iso4217"
CASE_NS = "urn:herculean:public-replay-fact"
UNITS = {"USD": (USD, "iso:USD"), "shares": (SHARES, "xbrli:shares")}
FACT_ID = "reviewed-fact"


def _fixture(case_id: str, observation: dict[str, str]) -> bytes:
    ns = f"{{{INSTANCE_NS}}}"
    root = etree.Element(
        f"{ns}xbrl", nsmap={"xbrli": INSTANCE_NS, "iso": CURRENCY_NS, "case": CASE_NS}
    )
    context = etree.SubElement(root, f"{ns}context", id="reporting")
    entity = etree.SubElement(context, f"{ns}entity")
    identifier = etree.SubElement(entity, f"{ns}identifier", scheme="urn:herculean:replay")
    identifier.text = case_id
    period = etree.SubElement(context, f"{ns}period")
    etree.SubElement(period, f"{ns}instant").text = observation["instant"]
    unit = etree.SubElement(root, f"{ns}unit", id="reported-unit")
    etree.SubElement(unit, f"{ns}measure").text = UNITS[observation["unit"]][1]
    etree.SubElement(
        root,
        f"{{{CASE_NS}}}ReviewedDisclosure",
        id=FACT_ID,
        contextRef="reporting",
        unitRef="reported-unit",
        decimals="INF",
    ).text = observation["value"]
    return etree.tostring(root, pretty_print=True, encoding="UTF-8")


def replay(cases: list[dict], fixtures: Path | None = None) -> list[dict]:
    """Materialize replay results while retaining the original source links and scope."""
    output = []
    if fixtures is not None:
        fixtures.mkdir(parents=True, exist_ok=True)
    for case in cases:
        expected = case["expected"]
        disclosure = Disclosure(
            Decimal(expected["value"]), UNITS[expected["unit"]][0], expected.get("instant")
        )
        results = []
        for index, observation in enumerate(case["observations"], start=1):
            identity = f"{case['id']}-{index}"
            data = _fixture(case["id"], observation)
            if fixtures is not None:
                (fixtures / f"{identity}.xml").write_bytes(data)
            evidence = asdict(
                check_disclosure(parse_source(Source(data), identity), FACT_ID, disclosure)
            )
            results.append(
                {
                    key: observation[key]
                    for key in ("label", "url", "accession")
                    if key in observation
                }
                | evidence
            )
        output.append({**case, "observations": results})
    return output


def main() -> None:
    """Print the measured cases and optionally write an offline demo snapshot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--fixtures", type=Path)
    args = parser.parse_args()
    cases = json.loads((ROOT / "examples/use-cases.json").read_text())
    results = replay(cases, args.fixtures)
    if args.output:
        args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    for case in results:
        results_text = " → ".join(observation["status"] for observation in case["observations"])
        print(f"{case['title']}: {results_text}")


if __name__ == "__main__":
    main()
