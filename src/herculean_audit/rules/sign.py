"""Scoped negative-value checks backed by the published DQC concept catalog."""

import csv
import os
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
from pathlib import Path
from types import MappingProxyType

from herculean_audit.calcgraph.walk import numeric_groups, select_numeric
from herculean_audit.xbrl.model import Filing

from .dates import PERIODIC_FORMS, document_values
from .model import Finding
from .taxonomy import is_standard, local_name

RELEASE = "v31.0.6"
CATALOG_URL = (
    "https://raw.githubusercontent.com/DataQualityCommittee/dqc_us_rules/"
    f"{RELEASE}/dqc_us_rules/resources/DQC_US_0015/dqc_15_usgaap_2023_concepts.csv"
)
CATALOG_SHA256 = "7a9aedd9aee8dc749f8910f1d6bb6bd599c7b048b544d6cc22eae1e9ce923587"


@dataclass(frozen=True)
class SignCatalog:
    """The concepts and suffixes from a verified external release."""

    rules: MappingProxyType
    sha256: str

    @property
    def version(self) -> str:
        """Include the release and full configuration digest in the cache key."""
        return f"dqc-{RELEASE}-2023-undimensioned-preview.1:{self.sha256}"


def parse_sign_catalog(content: bytes, expected_hash: str) -> SignCatalog:
    """Validate the pinned file, then parse unique concept and rule-suffix pairs."""
    digest = sha256(content).hexdigest()
    if digest != expected_hash:
        raise ValueError("Unexpected DQC sign catalog hash")
    rules = {}
    suffixes = set()
    for row in csv.reader(StringIO(content.decode("utf-8-sig"))):
        if (
            len(row) != 2
            or not row[0].isascii()
            or not row[0].isdigit()
            or not row[1].isidentifier()
        ):
            raise ValueError("Invalid DQC sign catalog row")
        suffix, concept = row
        if concept in rules or suffix in suffixes:
            raise ValueError("Duplicate DQC sign catalog concept or suffix")
        rules[concept] = suffix
        suffixes.add(suffix)
    if not rules:
        raise ValueError("Empty DQC sign catalog")
    return SignCatalog(MappingProxyType(rules), digest)


def configured_sign_catalog() -> SignCatalog | None:
    """Load the optional pinned catalog from local storage."""
    value = os.getenv("HERCULEAN_SIGN_CATALOG")
    return parse_sign_catalog(Path(value).read_bytes(), CATALOG_SHA256) if value else None


def sign_findings(filing: Filing, catalog: SignCatalog) -> list[Finding]:
    """Check unambiguous undimensioned facts in supported US-GAAP 2023 periodic filings."""
    forms = document_values(filing, "DocumentType")
    if len(forms) != 1 or not forms <= PERIODIC_FORMS:
        return []
    findings = []
    for concept, groups in numeric_groups(filing).items():
        name = local_name(concept)
        suffix = catalog.rules.get(name)
        if suffix is None or not is_standard(concept, "us-gaap", name):
            continue
        if not concept.split("}", 1)[0].endswith("/2023"):
            continue
        for facts in groups.values():
            selected = select_numeric(facts)
            if selected is None or selected.fact.value >= 0:
                continue
            fact = selected.fact
            context = filing.contexts[fact.context_id]
            if context.dimensions or context.extra:
                continue
            findings.append(
                Finding(
                    f"DQC.US.0015.{suffix}",
                    catalog.version,
                    concept,
                    filing.labels.get(concept, name),
                    fact.context_id,
                    fact.unit_id,
                    fact.id,
                    fact.line,
                    fact.value,
                    "at least zero",
                    None,
                    None,
                    "The catalog lists this undimensioned concept as nonnegative.",
                )
            )
    return findings
