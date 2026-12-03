"""Read XML locally, preserving namespaces and rejecting external document types."""

import re
from decimal import Decimal

from lxml import etree

XBRLI = "{http://www.xbrl.org/2003/instance}"
LINK = "{http://www.xbrl.org/2003/linkbase}"
XLINK = "{http://www.w3.org/1999/xlink}"
XBRLDI = "{http://xbrl.org/2006/xbrldi}"
XSI = "{http://www.w3.org/2001/XMLSchema-instance}"
XSD = "{http://www.w3.org/2001/XMLSchema}"
DECIMAL_LEXICAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")


class XbrlError(ValueError):
    """The document cannot be parsed as a supported local XBRL instance."""


def xml_root(content: bytes) -> etree._Element:
    """Parse one XML document with entity expansion and network access disabled."""
    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        remove_comments=True,
        remove_pis=True,
    )
    try:
        root = etree.fromstring(content, parser)
    except etree.XMLSyntaxError as exc:
        raise XbrlError(f"Invalid XML: {exc.msg}") from exc
    if root.getroottree().docinfo.doctype:
        raise XbrlError("Document type declarations are disabled")
    return root


def qualified_name(element: etree._Element, lexical_name: str) -> str:
    """Expand a QName in the element's own namespace scope."""
    prefix, separator, local = lexical_name.strip().rpartition(":")
    if not local:
        raise XbrlError("Empty QName")
    namespace = element.nsmap.get(prefix if separator else None)
    if separator and namespace is None:
        raise XbrlError(f"Undeclared namespace prefix {prefix!r}")
    return f"{{{namespace}}}{local}" if namespace else local


def exact_decimal(value: str) -> Decimal:
    """Read the decimal lexical form without binary floats or unbounded exponents."""
    if len(value) > 120 or not DECIMAL_LEXICAL.fullmatch(value):
        raise XbrlError(f"Unsupported decimal value {value[:40]!r}")
    return Decimal(value)
