"""Load and fingerprint the complete set of local inputs that affect an audit."""

from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from .instance import parse_instance
from .linkbases import LINK_NAMES, parse_linkbases
from .model import Filing
from .xml import LINK, XBRLI, XLINK, XbrlError, xml_root

MAX_DOCUMENT_BYTES = 50 * 1024 * 1024


@dataclass(frozen=True)
class Source:
    """Extracted instance plus optional local linkbase and schema bytes."""

    instance: bytes
    schemas: dict[str, bytes] = field(default_factory=dict)
    linkbases: dict[str, bytes] = field(default_factory=dict)
    instance_name: str | None = None

    @property
    def instance_hash(self) -> str:
        """Hash of the original extracted instance bytes."""
        return sha256(self.instance).hexdigest()

    @property
    def fingerprint(self) -> str:
        """Hash all inputs with explicit boundaries, including their schema names."""
        digest = sha256()
        for name, content in [
            ("instance", self.instance),
            *((f"schema:{n}", c) for n, c in sorted(self.schemas.items())),
            *((f"linkbase:{n}", c) for n, c in sorted(self.linkbases.items())),
        ]:
            key = name.encode()
            digest.update(len(key).to_bytes(8, "big") + key)
            digest.update(len(content).to_bytes(8, "big"))
            digest.update(content)
        return digest.hexdigest()


def _read_xml(path: Path) -> bytes:
    with path.open("rb") as stream:
        content = stream.read(MAX_DOCUMENT_BYTES + 1)
    if len(content) > MAX_DOCUMENT_BYTES:
        raise XbrlError(f"{path.name} exceeds the 50 MiB document limit")
    return content


def _local_reference(href: str) -> str | None:
    try:
        target = urlsplit(href)
    except ValueError:
        return None
    if target.netloc or target.scheme:
        return None
    return PurePosixPath(unquote(target.path)).name


def related_linkbases(instance_name: str, instance: bytes, names: set[str]) -> dict[str, str]:
    """Resolve archive-local linkbases when the instance and taxonomy stems differ."""
    prefix = PurePosixPath(instance_name).stem.removesuffix("_htm")
    conventional = {kind: name for kind in LINK_NAMES if (name := f"{prefix}_{kind}.xml") in names}
    candidates = {name for name in names if name.endswith(tuple(f"_{k}.xml" for k in LINK_NAMES))}
    if candidates.issubset(conventional.values()):
        return conventional

    root = xml_root(instance)
    schema_stems = {
        reference.removesuffix(".xsd")
        for node in root.findall(f"{LINK}schemaRef")
        if (reference := _local_reference(node.get(f"{XLINK}href", ""))) in names
        and reference.endswith(".xsd")
    }
    explicit = {
        reference
        for node in root.findall(f"{LINK}linkbaseRef")
        if (reference := _local_reference(node.get(f"{XLINK}href", ""))) in candidates
    }
    result = {}
    for kind in LINK_NAMES:
        suffix = f"_{kind}.xml"
        matches = {name for name in explicit if name.endswith(suffix)}
        if not matches:
            matches = {f"{stem}{suffix}" for stem in schema_stems} & candidates
        if len(matches) > 1:
            raise XbrlError(f"Multiple referenced {kind} linkbases are unsupported")
        if matches:
            result[kind] = matches.pop()
        elif kind in conventional:
            result[kind] = conventional[kind]
    return result


def select_instance(names: set[str], read: Callable[[str], bytes]) -> tuple[str, bytes]:
    """Locate one extracted or legacy XML instance without guessing among multiple filings."""
    extracted = sorted(name for name in names if name.endswith("_htm.xml"))
    if len(extracted) == 1:
        return extracted[0], read(extracted[0])
    if extracted:
        raise XbrlError("Multiple extracted XBRL instances are unsupported")
    suffixes = tuple(f"_{kind}.xml" for kind in LINK_NAMES)
    instances = []
    for name in sorted(names):
        if name.endswith((".xml", ".xbrl")) and not name.endswith(suffixes):
            raw = read(name)
            try:
                root = xml_root(raw)
            except XbrlError:
                continue
            if root.tag == f"{XBRLI}xbrl":
                instances.append((name, raw))
    if len(instances) != 1:
        raise XbrlError("Expected one extracted or legacy XBRL instance")
    return instances[0]


def load_source(folder: Path) -> Source:
    """Read exactly one extracted instance and matching linkbases from a filing folder."""
    if not folder.is_dir():
        raise XbrlError(f"Filing directory does not exist: {folder}")
    names = {path.name for path in folder.iterdir() if path.is_file()}
    instance_name, content = select_instance(names, lambda name: _read_xml(folder / name))
    schemas = {name: _read_xml(folder / name) for name in sorted(names) if name.endswith(".xsd")}
    linkbases = {
        kind: _read_xml(folder / name)
        for kind, name in related_linkbases(instance_name, content, names).items()
    }
    return Source(content, schemas, linkbases, instance_name)


def parse_source(source: Source, filing_id: str | None = None) -> Filing:
    """Parse a source bundle and return issues alongside the available evidence."""
    contexts, units, facts, issues = parse_instance(source.instance)
    namespaces = {f.concept[1:].split("}", 1)[0] for f in facts if f.concept.startswith("{")}
    dimension_namespaces = {
        qname[1:].split("}", 1)[0]
        for context in contexts.values()
        for _, axis, member in context.dimensions
        for qname in (axis, member)
        if qname.startswith("{")
    }
    relationships, labels, link_issues, definitions = parse_linkbases(
        source.linkbases, source.schemas, namespaces, dimension_namespaces
    )
    if "cal" not in source.linkbases:
        issues.append("No calculation linkbase supplied")
    return Filing(
        filing_id or source.fingerprint,
        contexts,
        units,
        tuple(facts),
        tuple(relationships),
        labels,
        tuple(issues + link_issues),
        definitions,
    )
