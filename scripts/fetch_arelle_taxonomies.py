"""Prepare pinned public taxonomies for the network-disabled Arelle comparison."""

import argparse
import json
from hashlib import sha256
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import ZipFile

import httpx

MANIFEST = Path(__file__).with_name("arelle-taxonomies.json")


def _verified_input(client: httpx.Client, folder: Path, entry: dict) -> Path:
    path = folder / entry["file"]
    if path.is_file() and sha256(path.read_bytes()).hexdigest() == entry["sha256"]:
        return path
    response = client.get(entry["url"])
    response.raise_for_status()
    if sha256(response.content).hexdigest() != entry["sha256"]:
        raise ValueError(f"Unexpected SHA-256 for {entry['url']}")
    path.write_bytes(response.content)
    return path


def _write_sec_cache(cache: Path, member: PurePosixPath, payload: bytes) -> None:
    for scheme in ("http", "https"):
        target = cache / scheme / member
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)


def _cache_sec_taxonomy(path: Path, url: str, cache: Path) -> None:
    # SEC releases share catalog rewrite prefixes. Use the versioned URL paths
    # in the cache so one release cannot shadow a different year's files.
    directory = PurePosixPath(urlsplit(url).path).parent
    archive_base = PurePosixPath("xbrl.sec.gov", *directory.parts[1:])
    if path.suffix == ".xsd":
        _write_sec_cache(cache, archive_base / path.name, path.read_bytes())
        return
    with ZipFile(path) as archive:
        for entry in archive.infolist():
            member = PurePosixPath(entry.filename)
            if entry.is_dir() or member.suffix not in {".xsd", ".xml"}:
                continue
            if member.is_absolute() or ".." in member.parts:
                raise ValueError(f"Unexpected SEC archive path in {path.name}: {member}")
            if "META-INF" in member.parts:
                continue
            if len(member.parts) == 1 and directory != PurePosixPath("/"):
                member = archive_base / member
            if member.parts[0] != "xbrl.sec.gov":
                raise ValueError(f"Unexpected SEC archive path in {path.name}: {member}")
            _write_sec_cache(cache, member, archive.read(entry))


def main() -> None:
    """Reuse verified local copies and map SEC archives into an isolated cache."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, default=Path("data/taxonomy-packages"))
    parser.add_argument("--cache", type=Path, default=Path("data/arelle-cache"))
    args = parser.parse_args()
    args.packages.mkdir(parents=True, exist_ok=True)
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        for entry in entries:
            path = _verified_input(client, args.packages, entry)
            if entry["url"].startswith("https://xbrl.sec.gov/"):
                _cache_sec_taxonomy(path, entry["url"], args.cache)
    print(f"Verified {len(entries)} taxonomy inputs in {args.packages}; SEC cache at {args.cache}")


if __name__ == "__main__":
    main()
