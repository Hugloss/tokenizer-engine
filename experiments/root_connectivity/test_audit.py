"""Lossless EXP010 receipt and source-hash negative controls."""

import hashlib
import lzma
from pathlib import Path
import unittest

from audit import audit_bytes, audit_file, EXPECTED_SOURCE_HASHES
import benchmark
import connectivity
import preflight

DIR=Path(__file__).parent
RECEIPT=DIR / "receipt_010.json.xz"
SOURCE_PATHS={"benchmark.py":Path(benchmark.__file__),
              "connectivity.py":Path(connectivity.__file__),
              "preflight.py":Path(preflight.__file__)}


class ReceiptTests(unittest.TestCase):
    def test_exact_packed_receipt_replays(self):
        r=audit_file(RECEIPT,preflight_path=Path(preflight.__file__))
        self.assertTrue(r["verified"])
        self.assertEqual(r["scenarios"],4)

    def test_bit_flip_rejected(self):
        data=bytearray(RECEIPT.read_bytes())
        data[100]^=1
        with self.assertRaises(ValueError):
            audit_bytes(bytes(data),source_paths=SOURCE_PATHS)

    def test_cleanly_recompressed_rewrite_rejected(self):
        raw=lzma.decompress(RECEIPT.read_bytes())
        modified=raw.replace(b'"experiment": "010"',b'"experiment": "011"')
        self.assertNotEqual(raw,modified)
        with self.assertRaises(ValueError):
            audit_bytes(lzma.compress(modified),source_paths=SOURCE_PATHS)

    def test_trailing_stream_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes()+b"x",source_paths=SOURCE_PATHS)

    def test_missing_source_path_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes(),source_paths={"benchmark.py":SOURCE_PATHS["benchmark.py"]})

    def test_mismatched_frozen_source_hash_rejected(self):
        src={**SOURCE_PATHS,"connectivity.py":RECEIPT}
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes(),source_paths=src)


if __name__=="__main__":
    unittest.main()
