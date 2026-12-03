"""Parse XBRL 2.1 instance XML into facts, contexts, and units."""

from lxml import etree

from .model import Context, Fact, Unit
from .xml import XBRLDI, XBRLI, XSI, XbrlError, exact_decimal, qualified_name, xml_root


def _node_identity(node: etree._Element) -> tuple:
    return (
        node.tag,
        tuple(sorted(node.attrib.items())),
        node.text or "",
        tuple((_node_identity(child), child.tail or "") for child in node),
    )


def _context(element: etree._Element) -> Context:
    entity = element.find(f"{XBRLI}entity/{XBRLI}identifier")
    period = element.find(f"{XBRLI}period")
    if entity is None or not entity.text or period is None:
        raise XbrlError("Context needs an entity identifier and a period")
    start = period.findtext(f"{XBRLI}startDate")
    end = period.findtext(f"{XBRLI}endDate")
    instant = period.findtext(f"{XBRLI}instant")
    if instant and len(period) == 1:
        kind, end = "instant", instant
    elif start and end and len(period) == 2:
        kind = "duration"
    elif period.find(f"{XBRLI}forever") is not None and len(period) == 1:
        kind = "forever"
    else:
        raise XbrlError("Unrecognized period")
    dimensions = []
    extra = []
    for location, section in (
        ("segment", element.find(f"{XBRLI}entity/{XBRLI}segment")),
        ("scenario", element.find(f"{XBRLI}scenario")),
    ):
        if section is None:
            continue
        for member in section:
            if member.tag == f"{XBRLDI}explicitMember":
                axis = qualified_name(member, member.get("dimension", ""))
                dimensions.append((location, axis, qualified_name(member, member.text or "")))
            elif member.tag == f"{XBRLDI}typedMember" and len(member) == 1:
                axis = qualified_name(member, member.get("dimension", ""))
                dimensions.append((location, axis, repr(_node_identity(member[0]))))
            else:
                extra.append((location, repr(_node_identity(member))))
    return Context(
        element.attrib["id"],
        entity.get("scheme", ""),
        entity.text.strip(),
        kind,
        start,
        end,
        tuple(sorted(dimensions)),
        tuple(extra),
    )


def _measures(element: etree._Element) -> tuple[str, ...]:
    return tuple(
        sorted(qualified_name(item, item.text or "") for item in element.findall(f"{XBRLI}measure"))
    )


def _unit(element: etree._Element) -> Unit:
    divide = element.find(f"{XBRLI}divide")
    if divide is None:
        numerator, denominator = _measures(element), ()
    else:
        top = divide.find(f"{XBRLI}unitNumerator")
        bottom = divide.find(f"{XBRLI}unitDenominator")
        if top is None or bottom is None or not (denominator := _measures(bottom)):
            raise XbrlError("Divide unit needs numerator and denominator")
        numerator = _measures(top)
    if not numerator:
        raise XbrlError("Unit needs a measure")
    return Unit(element.attrib["id"], numerator, denominator)


def _index(nodes, parse, issues: list[str]) -> dict:
    index = {}
    duplicates = set()
    for node in nodes:
        try:
            item = parse(node)
            if item.id in index:
                duplicates.add(item.id)
            index[item.id] = item
        except (XbrlError, KeyError) as exc:
            issues.append(f"line {node.sourceline}: {exc}")
    for id_ in sorted(duplicates):
        issues.append(f"Duplicate definition for {id_}")
        del index[id_]
    return index


def _read_accuracy(node: etree._Element, value) -> int | str | None:
    accuracy = node.get("decimals")
    if accuracy is not None:
        if accuracy == "INF":
            return accuracy
        decimals = int(accuracy)
    elif (precision := node.get("precision")) is not None:
        if precision == "INF" or not value:
            return "INF"
        digits = int(precision)
        if digits <= 0:
            return None
        decimals = digits - value.adjusted() - 1
    else:
        return None
    return decimals if -120 <= decimals <= 120 else None


def parse_instance(
    content: bytes,
) -> tuple[dict[str, Context], dict[str, Unit], list[Fact], list[str]]:
    """Extract supported facts and report malformed metadata or non-comparable values."""
    root = xml_root(content)
    if root.tag != f"{XBRLI}xbrl":
        raise XbrlError("Expected an extracted XBRL instance with an xbrli:xbrl root")
    issues: list[str] = []
    contexts = _index(root.findall(f"{XBRLI}context"), _context, issues)
    units = _index(root.findall(f"{XBRLI}unit"), _unit, issues)
    facts = []
    for node in root:
        context = node.get("contextRef")
        if context is None:
            continue
        unit = node.get("unitRef")
        nil = node.get(f"{XSI}nil") in ("true", "1")
        value, decimals = None, None
        raw = "".join(node.itertext()).strip()
        if context not in contexts:
            issues.append(f"line {node.sourceline}: unknown context {context}")
        if unit is not None and unit not in units:
            issues.append(f"line {node.sourceline}: unknown unit {unit}")
        if unit is not None and not nil:
            try:
                value = exact_decimal(raw)
                decimals = _read_accuracy(node, value)
                if decimals is None:
                    issues.append(f"line {node.sourceline}: missing or unsupported fact accuracy")
            except ValueError as exc:
                issues.append(f"line {node.sourceline}: {exc}")
        facts.append(
            Fact(
                node.tag, context, unit, raw, value, decimals, nil, node.get("id"), node.sourceline
            )
        )
    return contexts, units, facts, issues
