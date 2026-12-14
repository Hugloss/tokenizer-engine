"""Experimental text primitives; importing this module does not import Torch."""

from .utf8 import ByteEncoding, decode_utf8, encode_utf8

__all__ = ["ByteEncoding", "decode_utf8", "encode_utf8"]
__version__ = "0.1.0.dev0"

