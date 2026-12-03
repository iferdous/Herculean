"""Return bounded text excerpts from the same XML input the parser scored."""

import codecs
import re

XML_ENCODING = re.compile(rb'<\?xml\s[^>]*\bencoding\s*=\s*["\']([A-Za-z0-9_.-]+)["\']')


def excerpt(content: bytes, line: int, radius: int = 2) -> list[dict]:
    """Share nearby XML lines without interpreting their contents as markup."""
    if content.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        encoding = "utf-32"
    elif content.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = "utf-16"
    elif declaration := XML_ENCODING.search(content[:256]):
        encoding = declaration.group(1).decode("ascii")
    else:
        encoding = "utf-8-sig"
    try:
        text = content.decode(encoding)
    except (LookupError, UnicodeError):
        text = content.decode("utf-8", errors="replace")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if not 1 <= line <= len(lines) or not 0 <= radius <= 4:
        return []
    return [
        {"line": index + 1, "text": lines[index][:4096], "truncated": len(lines[index]) > 4096}
        for index in range(max(0, line - radius - 1), min(len(lines), line + radius))
    ]
