"""Strict UTF-8 byte IDs and code-point-to-byte boundary offsets."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ByteEncoding:
    """Byte IDs and an offset for every code-point boundary, including the end."""

    ids: tuple[int, ...] = field(repr=False)
    codepoint_byte_offsets: tuple[int, ...]


def encode_utf8(text: str) -> ByteEncoding:
    """Encode without normalization or unknown-symbol replacement.

    Offsets index Python Unicode code points, not user-perceived grapheme
    clusters. Byte ID 0 is an actual NUL, so consumers must not silently use it
    as a padding ID. Lone surrogates are not valid Unicode scalar values.
    """
    if type(text) is not str:
        raise TypeError("text must be a plain string")
    encoded = None
    try:
        encoded = text.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        pass
    if encoded is None:
        raise ValueError("text contains a lone surrogate and cannot be encoded as strict UTF-8")
    offsets = [0]
    for character in text:
        point = ord(character)
        width = 1 if point < 0x80 else 2 if point < 0x800 else 3 if point < 0x10000 else 4
        offsets.append(offsets[-1] + width)
    return ByteEncoding(tuple(encoded), tuple(offsets))


def decode_utf8(ids: bytes | bytearray | list[int] | tuple[int, ...]) -> str:
    """Decode a complete valid UTF-8 sequence of exact integer IDs in 0..255.

    Individual learned byte spans need not be independently decodable; join
    their byte IDs first. Invalid UTF-8 is rejected, never replaced or ignored.
    """
    if type(ids) not in (bytes, bytearray, list, tuple):
        raise TypeError("byte IDs must be bytes, bytearray, a list, or a tuple")
    if any(type(value) is not int or not 0 <= value <= 255 for value in ids):
        raise ValueError("each byte ID must be an integer in 0..255")
    decoded = None
    try:
        decoded = bytes(ids).decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        pass
    if decoded is None:
        raise ValueError("byte IDs do not form valid UTF-8")
    return decoded

