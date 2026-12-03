"""Decode bounded uploads as extracted instances or flat filing bundles."""

from io import BytesIO
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile

from herculean_audit.xbrl.linkbases import LINK_NAMES
from herculean_audit.xbrl.source import MAX_DOCUMENT_BYTES, Source
from herculean_audit.xbrl.xml import XbrlError

MEDIA_TYPES = {"application/xml", "text/xml", "application/zip", "application/octet-stream"}


def decode_upload(content: bytes, media_type: str) -> Source:
    """Read inputs without extracting files onto the filesystem."""
    if media_type != "application/zip":
        return Source(content)
    try:
        with ZipFile(BytesIO(content)) as archive:
            entries = [item for item in archive.infolist() if not item.is_dir()]
            if len(entries) > 64 or sum(item.file_size for item in entries) > MAX_DOCUMENT_BYTES:
                raise XbrlError("Expanded XBRL bundle exceeds size limits")
            names = [entry.filename for entry in entries]
            if any(PurePosixPath(name).name != name or "\\" in name for name in names):
                raise XbrlError("Use a flat ZIP bundle containing the XBRL files")
            if len(set(names)) != len(names):
                raise XbrlError("The XBRL ZIP bundle contains duplicate filenames")
            instances = [name for name in names if name.endswith("_htm.xml")]
            if len(instances) != 1:
                raise XbrlError("The ZIP bundle must contain exactly one *_htm.xml instance")
            instance = instances[0]
            prefix = instance.removesuffix("_htm.xml")
            return Source(
                archive.read(instance),
                {name: archive.read(name) for name in names if name.endswith(".xsd")},
                {
                    kind: archive.read(name)
                    for kind in LINK_NAMES
                    if (name := f"{prefix}_{kind}.xml") in names
                },
            )
    except (BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise XbrlError("The XBRL bundle is unreadable") from exc
