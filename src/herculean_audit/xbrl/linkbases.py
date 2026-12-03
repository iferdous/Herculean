"""Parse local relationship networks and resolve concepts without downloading schemas."""

from collections import defaultdict
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

from .model import Relationship
from .xml import LINK, XLINK, XSD, XbrlError, exact_decimal, xml_root

LABEL_ROLE = "http://www.xbrl.org/2003/role/label"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
LINK_NAMES = {"cal": "calculation", "def": "definition", "pre": "presentation", "lab": "label"}


def _schema_ids(schemas: dict[str, bytes]) -> dict[tuple[str, str], str]:
    ids = {}
    for name, content in schemas.items():
        root = xml_root(content)
        if root.tag != f"{XSD}schema" or not (namespace := root.get("targetNamespace")):
            raise XbrlError(f"Invalid taxonomy schema {name}")
        for node in root.findall(f"{XSD}element"):
            if node.get("id") and node.get("name"):
                ids[name, node.attrib["id"]] = f"{{{namespace}}}{node.attrib['name']}"
    return ids


def _locator(href: str, ids: dict, namespaces: set[str]) -> str:
    source = urlsplit(href)
    file = PurePosixPath(source.path).name
    fragment = unquote(source.fragment)
    if (file, fragment) in ids:
        return ids[file, fragment]
    family, _, concept = fragment.partition("_")
    # SEC taxonomy IDs conventionally use the taxonomy family, independent of the
    # namespace prefix the filer chose for this instance.
    matches = {
        ns for ns in namespaces if family and f"/{family}/" in ns and file.startswith(f"{family}-")
    }
    version = {ns for ns in matches if ns.rsplit("/", 1)[-1] in file}
    matches = version or matches
    if concept and len(matches) == 1:
        return f"{{{matches.pop()}}}{concept}"
    raise XbrlError(f"Unresolved concept locator {href[:200]}")


def parse_linkbases(
    linkbases: dict[str, bytes], schemas: dict[str, bytes], namespaces: set[str]
) -> tuple[list[Relationship], dict[str, str], list[str]]:
    """Read calculation, presentation, definition, and English standard label arcs."""
    ids = _schema_ids(schemas)
    relationships: list[Relationship] = []
    labels: dict[str, str] = {}
    issues: list[str] = []
    for kind, content in sorted(linkbases.items()):
        name = LINK_NAMES[kind]
        root = xml_root(content)
        if root.tag != f"{LINK}linkbase":
            raise XbrlError(f"Expected an XBRL {name} linkbase")
        for link in root.findall(f"{LINK}{name}Link"):
            role = link.get(f"{XLINK}role", "")
            locators: dict[str, list[str]] = defaultdict(list)
            resources: dict[str, list[str]] = defaultdict(list)
            for loc in link.findall(f"{LINK}loc"):
                try:
                    concept = _locator(loc.get(f"{XLINK}href", ""), ids, namespaces)
                    locators[loc.attrib[f"{XLINK}label"]].append(concept)
                except (XbrlError, KeyError) as exc:
                    issues.append(f"{kind} line {loc.sourceline}: {exc}")
                    if kind == "cal" and (label := loc.get(f"{XLINK}label")):
                        locators[label].append(f"urn:herculean:unresolved:{label}")
            for label in link.findall(f"{LINK}label"):
                if label.get(f"{XLINK}role") == LABEL_ROLE and label.get(XML_LANG, "").startswith(
                    "en"
                ):
                    resources[label.get(f"{XLINK}label", "")].append(
                        "".join(label.itertext()).strip()
                    )
            for arc in link.findall(f"{LINK}{name}Arc"):
                parents = locators.get(arc.get(f"{XLINK}from", ""), [])
                target = arc.get(f"{XLINK}to", "")
                if kind == "lab":
                    if arc.get("use") != "prohibited":
                        for parent in parents:
                            for label_value in resources.get(target, []):
                                labels.setdefault(parent, label_value)
                    continue
                children = locators.get(target, [])
                if not parents or not children:
                    issues.append(f"{kind} line {arc.sourceline}: unresolved arc endpoint")
                    if not parents or kind != "cal":
                        continue
                    children = [f"urn:herculean:unresolved:{target}"]
                try:
                    order = exact_decimal(arc.get("order", "1"))
                    weight = exact_decimal(arc.get("weight", "1")) if kind == "cal" else None
                    priority = int(arc.get("priority", "0"))
                    if weight == 0:
                        raise XbrlError("Zero weight")
                except ValueError as exc:
                    issues.append(f"{kind} line {arc.sourceline}: {exc}")
                    if kind != "cal":
                        continue
                    # Retain an unavailable contributor so an invalid arc cannot
                    # turn an incomplete subtotal into a false calculation finding.
                    order, weight, priority = exact_decimal("1"), exact_decimal("1"), 0
                    children = [f"urn:herculean:invalid-arc:{arc.sourceline}"]
                for parent in parents:
                    for child in children:
                        relationships.append(
                            Relationship(
                                kind,
                                role,
                                arc.get(f"{XLINK}arcrole", ""),
                                parent,
                                child,
                                order,
                                weight,
                                priority,
                                arc.get("use") == "prohibited",
                            )
                        )
    return relationships, labels, issues
