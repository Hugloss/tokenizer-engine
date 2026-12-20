"""Read-only EXP005 inputs. No fitting, downloads or receipt generation."""

from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

from summarize import ROOT, SOURCE_COMMIT


def _read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'expected ordinary EXP005 file: {path.name}')
    return path.read_bytes()


def receipt_pins():
    """Use the original verification and per-run index as the only pin sources."""
    verification = json.loads(_read(ROOT / 'verification_005.json'))
    path = ROOT / 'summary_005.json'
    if verification['receipt_index'] != path.relative_to(ROOT.parents[1]).as_posix():
        raise ValueError('wrong EXP005 receipt index')
    index = json.loads(_read(path))
    if (verification['source_commit'] != SOURCE_COMMIT or index['source_commit'] != SOURCE_COMMIT
            or verification['source_sha256'] != index['source_sha256']):
        raise ValueError('inconsistent EXP005 source identity')
    archive_sha = verification['raw_receipts_archive_sha256']
    rows = index['per_run_both_unseen']
    pins = {row['filename']: row['sha256'] for row in rows}
    if (len(rows) != verification['completed_fits'] or len(pins) != 32
            or len(rows) != len(pins) or len(set(pins.values())) != len(pins)
            or any(row['filename'] != f"{row['track']}_{row['arm']}_{row['seed']}.json"
                   or not re.fullmatch(r'[a-z0-9_]+\.json', row['filename']) for row in rows)
            or any(not re.fullmatch(r'[0-9a-f]{64}', digest)
                   for digest in (archive_sha, *pins.values()))):
        raise ValueError('invalid EXP005 receipt pins')
    return archive_sha, pins


def unpack_verified(archive: Path, destination: Path, archive_sha: str, pins: dict):
    """Stage only pinned JSON files in a caller-owned temporary directory."""
    raw = _read(archive)
    if sha256(raw).hexdigest() != archive_sha:
        raise ValueError('EXP005 archive SHA-256 mismatch')
    remaining = set(pins)
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:xz') as members:
        for member in members:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('unsafe EXP005 archive path')
            if member.isdir():
                continue
            if not member.isfile() or path.name not in remaining:
                raise ValueError('unexpected or duplicate EXP005 archive entry')
            remaining.remove(path.name)
            with members.extractfile(member) as source:
                data = source.read()
            if sha256(data).hexdigest() != pins[path.name]:
                raise ValueError('EXP005 receipt SHA-256 mismatch')
            with (destination / path.name).open('xb') as output:
                output.write(data)
    if remaining:
        raise ValueError('incomplete EXP005 archive')
