"""Optional external inputs for private lexical preflights. No package dependency."""
from contextlib import contextmanager


@contextmanager
def lexical_stream(directory, pin, *, receipt_sha256, **review):
    """Pass the yielded triple to verify_morph_original inside this context."""
    from data_acquisition.readers import open_receipted_original

    with open_receipted_original(directory, pin, receipt_sha256=receipt_sha256,
                                  **review) as (stream, receipt):
        yield stream, receipt, receipt_sha256


def lexical_bytes(directory, pin, *, receipt_sha256, **review):
    """Return one SweFN/SweWiC preflight triple after the final byte check."""
    from data_acquisition.verified import BytePin

    if type(pin) is not BytePin:
        raise ValueError("use lexical_stream for streamed originals")
    with lexical_stream(directory, pin, receipt_sha256=receipt_sha256, **review) as triple:
        stream, receipt, digest = triple
        raw = stream.read(pin.expected_bytes + 1)
        if len(raw) != pin.expected_bytes:
            raise ValueError("unexpected lexical input size")
    return raw, receipt, digest
