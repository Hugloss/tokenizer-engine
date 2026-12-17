"""Streaming extraction from headered fastText text vectors."""
import hashlib
import gzip
import numpy as np
from features import normalize
from semantic_vectors import SemanticVectors

def extract(path, vocabulary, *, expected_sha256, dimensions=300):
    wanted = {normalize(w) for w in vocabulary}
    if "" in wanted or dimensions < 1:
        raise ValueError("invalid vocabulary or dimensions")
    with open(path, "rb") as raw:
        digest = hashlib.sha256()
        for chunk in iter(lambda: raw.read(1024*1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != expected_sha256:
            raise ValueError("resource checksum mismatch")
        raw.seek(0)
        stream = gzip.GzipFile(fileobj=raw) if str(path).endswith(".gz") else raw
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
        vectors = SemanticVectors(found)
    return vectors, {"sha256": expected_sha256, "dimensions": width,
                     "requested": len(wanted), "found": sorted(found),
                     "missing": sorted(wanted - found.keys())}
