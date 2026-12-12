"""Update an existing BagIt bag after some of its payload files changed.

Only the changed files are re-hashed (never the whole payload), so this stays fast on large
video bags. Used by fix_sc_sidecars, remake_servicecopy_bags and json_updater.

Rules (approved December 2026):
  manifest-md5.txt     lines for changed files are rewritten in place; changed files not yet
                       listed are appended; every other line is left exactly as it was
  bag-info.txt         Payload-Oxum recalculated from data/ (added if missing)
  tagmanifest-md5.txt  bag-info.txt and manifest-md5.txt lines rewritten in place; repeated
                       lines for the same file are dropped
  line format          lines we write use "md5  path" (two spaces), as in bags made with
                       bagit-python 1.8; one space (bagit-python 1.9) is equally valid
"""
from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path
from typing import Iterable

CHUNK_SIZE = 1024 * 1024
MANIFEST = 'manifest-md5.txt'
TAGMANIFEST = 'tagmanifest-md5.txt'
BAG_INFO = 'bag-info.txt'
_LINE = re.compile(r'^(\S+)\s+(.+?)\s*$')

_default_log = logging.getLogger(__name__)


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(CHUNK_SIZE), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _entry(checksum: str, path: str) -> str:
    return f'{checksum}  {path}\n'


def _parse(line: str) -> tuple[str, str] | None:
    """(checksum, path) for a manifest line, or None for blank/unparseable lines."""
    match = _LINE.match(line.rstrip('\r\n'))
    return (match.group(1), match.group(2)) if match else None


def _read_lines(path: Path) -> list[str]:
    with open(path, 'r', encoding='utf-8') as f:
        return f.readlines()


def _write_lines(path: Path, lines: list[str]) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(lines)


def update_manifest(bag_path: Path, changed: Iterable[str], log: logging.Logger = _default_log) -> bool:
    """Re-hash `changed` (paths relative to the bag, e.g. 'data/x.json') in manifest-md5.txt.

    Returns False if the bag has no manifest-md5.txt.
    """
    manifest_path = bag_path / MANIFEST
    if not manifest_path.exists():
        return False
    pending = {str(p).replace('\\', '/') for p in changed}
    lines = []
    for line in _read_lines(manifest_path):
        parsed = _parse(line)
        if parsed and parsed[1] in pending:
            rel = parsed[1]
            pending.discard(rel)
            full = bag_path / rel
            if full.is_file():
                lines.append(_entry(md5(full), rel))
                continue
            log.warning(f'File not found for manifest update: {full}')
        lines.append(line if line.endswith('\n') else line + '\n')
    for rel in sorted(pending):
        full = bag_path / rel
        if full.is_file():
            lines.append(_entry(md5(full), rel))
        else:
            log.warning(f'File not found for manifest update: {full}')
    _write_lines(manifest_path, lines)
    log.info(f'Updated {MANIFEST}')
    return True


def payload_oxum(bag_path: Path) -> str:
    total_size = total_files = 0
    for file_path in (bag_path / 'data').rglob('*'):
        if file_path.is_file():
            total_size += file_path.stat().st_size
            total_files += 1
    return f'{total_size}.{total_files}'


def update_payload_oxum(bag_path: Path, log: logging.Logger = _default_log) -> bool:
    """Recalculate Payload-Oxum in bag-info.txt. Returns False if data/ or bag-info.txt is missing."""
    bag_info_path = bag_path / BAG_INFO
    if not (bag_path / 'data').exists() or not bag_info_path.exists():
        return False
    oxum = payload_oxum(bag_path)
    lines, found = [], False
    for line in _read_lines(bag_info_path):
        if line.startswith('Payload-Oxum:'):
            if not found:
                lines.append(f'Payload-Oxum: {oxum}\n')
            found = True
        else:
            lines.append(line)
    if not found:
        if lines and not lines[-1].endswith('\n'):
            lines[-1] += '\n'
        lines.append(f'Payload-Oxum: {oxum}\n')
    _write_lines(bag_info_path, lines)
    log.info(f'Updated Payload-Oxum to {oxum}')
    return True


def update_tagmanifest(bag_path: Path, log: logging.Logger = _default_log) -> bool:
    """Re-hash bag-info.txt and manifest-md5.txt in tagmanifest-md5.txt. False if it is missing."""
    tagmanifest_path = bag_path / TAGMANIFEST
    if not tagmanifest_path.exists():
        return False
    lines, seen = [], set()
    for line in _read_lines(tagmanifest_path):
        parsed = _parse(line)
        if parsed:
            name = parsed[1]
            if name in seen:
                continue  # repeated entry (left behind by an older json_updater)
            seen.add(name)
            if name in (MANIFEST, BAG_INFO) and (bag_path / name).exists():
                lines.append(_entry(md5(bag_path / name), name))
                continue
        lines.append(line if line.endswith('\n') else line + '\n')
    _write_lines(tagmanifest_path, lines)
    log.info(f'Updated {TAGMANIFEST}')
    return True


def update_bag(bag_path: Path, changed: Iterable[str], log: logging.Logger = _default_log) -> None:
    """Manifest, Payload-Oxum, then tagmanifest: the order matters (each hashes the one before)."""
    update_manifest(bag_path, changed, log)
    update_payload_oxum(bag_path, log)
    update_tagmanifest(bag_path, log)
