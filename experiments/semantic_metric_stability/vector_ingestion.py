"""Extract vectors from a caller-admitted local file in one forward pass."""
from contextlib import ExitStack
import gzip
import hashlib
import io

import numpy as np
from features import normalize
from semantic_vectors import SemanticVectors


class _DigestReader(io.RawIOBase):
    """Hash the original bytes as they enter the parser, before decompression."""

    def __init__(self, source):
        self.source = source
        self.digest = hashlib.sha256()

    def readable(self):
        return True

    def readinto(self, buffer):
        n = self.source.readinto(buffer)
        if n:
            self.digest.update(memoryview(buffer)[:n])
        return n


def extract(path, vocabulary, *, expected_sha256, dimensions=300):
    wanted = {normalize(w) for w in vocabulary}
    if "" in wanted or dimensions < 1:
        raise ValueError("invalid vocabulary or dimensions")
    with ExitStack() as stack:
        raw = stack.enter_context(open(path, "rb"))
        reader = _DigestReader(raw)
        stream = stack.enter_context(io.BufferedReader(reader))
        if str(path).endswith(".gz"):
            stream = stack.enter_context(gzip.GzipFile(fileobj=stream, mode="rb"))
        header = stream.readline().split()
        if len(header) != 2:
            raise ValueError("invalid header")
        count, width = map(int, header)
        if count < 0 or width != dimensions:
            raise ValueError("invalid header dimensions")
        found = {}
        seen = 0
        for line in stream:
            fields = line.split()
            seen += 1
            if len(fields) != width + 1:
                raise ValueError("invalid row width")
            key = normalize(fields[0].decode("utf-8"))
            if key not in wanted:
                continue
            if key in found:
                raise ValueError("normalized vocabulary collision")
            found[key] = np.asarray(fields[1:], dtype=float)
        if seen != count:
            raise ValueError("resource row count mismatch")
        # Exhaust the complete stream, including rows outside the vocabulary.
        actual = reader.digest.hexdigest()
        if actual != expected_sha256:
            raise ValueError("resource checksum mismatch")
    return SemanticVectors(found), {
        "sha256": actual, "dimensions": width, "requested": len(wanted),
        "found": sorted(found), "missing": sorted(wanted - found.keys()),
    }
