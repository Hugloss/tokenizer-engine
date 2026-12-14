"""WSD002: replay and corruption rejection with complete retained negative rows."""

import base64
import json
import lzma
from pathlib import Path
import unittest

from audit import audit, verify, verify_packed
from benchmark import run, canonical

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "receipt_WSD002.json.xz"
PACKED = HERE / "receipt_WSD002.packed.json"


class AuditTests(unittest.TestCase):
    def test_exact_frozen_receipt_verification(self):
        result = audit(PACKED)
        self.assertTrue(result["audited"])
        self.assertEqual(result["rows"], 900)
        self.assertEqual(result["learned_test_unsafe"], 15)
        self.assertEqual(result["learned_shift_unsafe"], 36)

    def test_archive_byte_mutation_rejected(self):
        original = bytearray(lzma.compress(canonical(run()), preset=6, format=lzma.FORMAT_XZ))
        original[-7] ^= 16
        with self.assertRaises(ValueError):
            verify(bytes(original))

    def test_unknown_suffix_or_duplicate_stream_rejected(self):
        with self.assertRaises(ValueError):
            verify(lzma.compress(canonical(run()), preset=6, format=lzma.FORMAT_XZ) + b"BAD")

    def test_invalid_base64_rejected(self):
        with self.assertRaises(ValueError):
            verify(b"invalid%xz", base64_encoded=True)

    def test_altered_label_receipt_rejected(self):
        data = run()
        data["rows"][0]["gold"] = "demolition" if data["rows"][0]["gold"] != "demolition" else "travel"
        altered = lzma.compress(canonical(data), format=lzma.FORMAT_XZ, preset=6)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify(altered)

    def test_original_and_base64_receipts_equivalent(self):
        raw = lzma.compress(canonical(run()), preset=6, format=lzma.FORMAT_XZ)
        self.assertEqual(verify(raw), verify(base64.b64encode(raw), base64_encoded=True))
        self.assertEqual(verify(raw), audit(PACKED))

    def test_corrupted_packed_projection_rejected(self):
        modified = bytearray(PACKED.read_bytes())
        modified[12] ^= 1
        with self.assertRaises(ValueError):
            verify_packed(bytes(modified))


if __name__ == "__main__":
    unittest.main()
