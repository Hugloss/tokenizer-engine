"""Conservative scan of pinned repository fixtures not covered by source audit.

Includes JSON, JSONL, archived JSON receipts/fixtures and benchmark source.
No execution, per-row output, raw dataset inference or history claim.
"""
import ast
import base64
from collections import Counter
import gzip
from hashlib import sha1
from io import BytesIO
import json
import lzma
from pathlib import PurePosixPath
import re

from .morphology_exposure_audit import ExposureAudit, _words
from .morphology_partition import _digest


_MAX_TEXT = 64 * 1024 * 1024


def _text(raw, path):
    name = path
    if name.endswith(".b64"):
        raw = base64.b64decode(b"".join(raw.split()), validate=True)
        name = name[:-4]
    if name.endswith(".xz"):
        reader = lzma.LZMADecompressor()
        raw = reader.decompress(raw, max_length=_MAX_TEXT + 1)
        if not reader.eof or reader.unused_data:
            raise ValueError("unbounded or trailing XZ stream")
        name = name[:-3]
    elif name.endswith(".gz"):
        with gzip.GzipFile(fileobj=BytesIO(raw), mode="rb") as f:
            raw = f.read(_MAX_TEXT + 1)
        name = name[:-3]
    if len(raw) > _MAX_TEXT:
        raise ValueError("fixture decoding exceeds text bound")
    return raw.decode("utf-8-sig"), name


def _strings(value):
    stack = [value]
    while stack:
        item = stack.pop()
        if type(item) is str:
            yield item
        elif type(item) is list:
            stack.extend(item)
        elif type(item) is dict:
            stack.extend(item.keys())
            stack.extend(item.values())


def fixture_exposure(*, files, pins, commit, prior_words):
    if (type(commit) is not str or re.fullmatch(r"[a-f0-9]{40}", commit) is None
            or type(files) is not dict or type(pins) is not dict or not pins
            or set(files) != set(pins) or not prior_words
            or any(type(w) is not str or not w.strip() for w in prior_words)):
        raise ValueError("explicit exact fixture inventory required")
    vocabulary = set(prior_words)
    counts = Counter()
    for path in sorted(pins):
        if (type(path) is not str or not path or "\\" in path
                or PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts):
            raise ValueError("invalid pinned fixture path")
        raw, expected = files[path], pins[path]
        if (type(raw) is not bytes or type(expected) is not tuple or len(expected) != 2
                or len(raw) != expected[1]
                or sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() != expected[0]):
            raise ValueError("fixture Git blob/length mismatch")
        try:
            text, name = _text(raw, path)
            vocabulary.update(_words(text))
            if name.endswith(".json"):
                for value in _strings(json.loads(text)):
                    vocabulary.update(_words(value))
            elif name.endswith(".jsonl"):
                for line in text.split("\n"):
                    # JSONL uses LF; a literal Unicode line separator may be
                    # inside a quoted string and is not a record boundary.
                    if line.strip():
                        for value in _strings(json.loads(line)):
                            vocabulary.update(_words(value))
            elif name.endswith(".py"):
                for node in ast.walk(ast.parse(text)):
                    if isinstance(node, ast.Constant) and type(node.value) is str:
                        vocabulary.update(_words(node.value))
        except (UnicodeError, ValueError, SyntaxError, EOFError, OSError, lzma.LZMAError):
            raise ValueError("fixture requires independent decode review: " + path) from None
        counts["files"] += 1
        counts["stored_bytes"] += len(raw)
        counts["decoded_utf8_bytes"] += len(text.encode("utf-8"))
        counts["compressed_files"] += path.endswith((".gz", ".xz", ".b64"))
    report = {"evidence_class": "exact-repository-fixture-exposure-v1",
              "commit": commit, "counts": dict(counts),
              "inventory_sha256": _digest(sorted((path, *pins[path]) for path in pins)),
              "exposure_sha256": _digest(sorted(vocabulary)), "exposure_words": len(vocabulary),
              "complete_historical_exposure": False, "source_execution_performed": False}
    return ExposureAudit(frozenset(vocabulary), json.dumps(report, sort_keys=True))
