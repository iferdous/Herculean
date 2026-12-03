"""Match standard concepts by taxonomy URI and name, independent of prefix."""

import re

TAXONOMIES = {
    "us-gaap": re.compile(r"https?://fasb\.org/us-gaap/\d{4}(?:-\d\d-\d\d)?"),
    "srt": re.compile(r"https?://fasb\.org/srt/\d{4}(?:-\d\d-\d\d)?"),
    "dei": re.compile(r"https?://xbrl\.sec\.gov/dei/\d{4}(?:q[1-4]|-\d\d-\d\d)?"),
}


def local_name(concept: str) -> str:
    """Return the local portion of an expanded concept name."""
    return concept.rsplit("}", 1)[-1]


def is_standard(concept: str, family: str, name: str) -> bool:
    """Match a standard concept without accepting a same-named filer extension."""
    namespace, separator, local = concept.removeprefix("{").partition("}")
    return bool(separator and local == name and TAXONOMIES[family].fullmatch(namespace))
