"""Verify bytes against an independently trusted digest, not publisher identity."""
import hashlib
import hmac
import re


def verify_archive(stream, expected_sha256, expected_size, *, max_bytes=128*1024*1024, max_reads=65536):
    """Return verified immutable bytes; never reopen the caller's source."""
    if type(expected_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("canonical SHA-256 required")
    if type(expected_size) is not int or type(max_bytes) is not int or not 0 < expected_size <= max_bytes:
        raise ValueError("invalid archive size or budget")
    if type(max_reads) is not int or max_reads < 2:
        raise ValueError("invalid read budget")
    buffer = bytearray(expected_size)
    reads = 0
    digest = hashlib.sha256()
    remaining = expected_size
    while remaining:
        if reads >= max_reads - 1:
            raise ValueError("archive read budget exhausted")
        reads += 1
        chunk = stream.read(min(remaining, 65536))
        if type(chunk) is not bytes or not chunk or len(chunk) > min(remaining, 65536):
            raise ValueError("invalid or truncated archive")
        offset = expected_size - remaining
        buffer[offset:offset + len(chunk)] = chunk
        digest.update(chunk)
        remaining -= len(chunk)
    tail = stream.read(1)
    if type(tail) is not bytes or tail:
        raise ValueError("unexpected archive suffix")
    if not hmac.compare_digest(digest.hexdigest(), expected_sha256):
        raise ValueError("archive digest mismatch")
    return bytes(buffer)
