"""Load and fingerprint the complete set of local inputs that affect an audit."""

from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

from .instance import parse_instance
from .linkbases import LINK_NAMES, parse_linkbases
from .model import Filing
from .xml import XbrlError

MAX_DOCUMENT_BYTES = 50 * 1024 * 1024


@dataclass(frozen=True)
class Source:
    """Extracted instance plus optional local linkbase and schema bytes."""

    instance: bytes
    schemas: dict[str, bytes] = field(default_factory=dict)
    linkbases: dict[str, bytes] = field(default_factory=dict)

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


def load_source(folder: Path) -> Source:
    """Read exactly one extracted instance and matching linkbases from a filing folder."""
    if not folder.is_dir():
        raise XbrlError(f"Filing directory does not exist: {folder}")
    instances = sorted(folder.glob("*_htm.xml"))
    if len(instances) != 1:
        raise XbrlError("Expected exactly one *_htm.xml extracted instance")
    instance = instances[0]
    prefix = instance.name.removesuffix("_htm.xml")
    schemas = {p.name: _read_xml(p) for p in sorted(folder.glob("*.xsd"))}
    linkbases = {}
    for kind in LINK_NAMES:
        path = folder / f"{prefix}_{kind}.xml"
        if path.is_file():
            linkbases[kind] = _read_xml(path)
    return Source(_read_xml(instance), schemas, linkbases)


def parse_source(source: Source, filing_id: str | None = None) -> Filing:
    """Parse a source bundle and return issues alongside the available evidence."""
    contexts, units, facts, issues = parse_instance(source.instance)
    namespaces = {f.concept[1:].split("}", 1)[0] for f in facts if f.concept.startswith("{")}
    relationships, labels, link_issues = parse_linkbases(
        source.linkbases, source.schemas, namespaces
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
    )
