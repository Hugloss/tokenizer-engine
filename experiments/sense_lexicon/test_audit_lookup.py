"""WSD003-L independent input, timing arithmetic and corruption controls."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from audit_lookup import audit, ARCHIVE_SHA256
from benchmark_lookup import fixture, N_QUERIES, N_SENSES, scan_lookup, write
from tokenizer_engine.sense_lexicon import SenseLexicon


HERE = Path(__file__).resolve().parent
RECEIPT = HERE / "receipt_lookup_WSD003.json"


class LookupAuditTests(unittest.TestCase):
    def test_receipt_and_source_pass_independent_audit(self):
        result = audit(RECEIPT)
        self.assertTrue(result["audited"])
        self.assertEqual(result["queries"], N_QUERIES)
        self.assertEqual(result["matched"], 7500)
        self.assertGreater(result["median_speedup"], 0)

    def test_corrupted_receipt_rejected_before_timing(self):
        source = bytearray(RECEIPT.read_bytes())
        source[len(source) // 2] ^= 1
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "corrupt.json"
            path.write_bytes(source)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                audit(path)

    def test_receipt_identical_bytes_and_frozen_source(self):
        self.assertEqual(hashlib.sha256(RECEIPT.read_bytes()).hexdigest(),
                         ARCHIVE_SHA256)
        report = json.loads(RECEIPT.read_bytes())
        self.assertEqual(report["senses"], N_SENSES)
        self.assertEqual(report["queries"], N_QUERIES)
        self.assertEqual(report["cpu_affinity"], [0, 1])

    def test_fixture_reference_matches_index(self):
        senses, forms, queries = fixture()
        lex = SenseLexicon(senses, forms, ())
        by_id = {x.sense_id: x for x in senses}
        self.assertEqual(len(senses), N_SENSES)
        self.assertEqual(len(queries), N_QUERIES)
        for q in queries[:1000]:
            self.assertEqual(scan_lookup(q, forms, by_id), lex.lookup(q))

    def test_repeat_calls_do_not_rebuild_manifest(self):
        senses, forms, queries = fixture()
        lex = SenseLexicon(senses, forms, ())
        fingerprint = lex.source_sha256
        for word in queries[:1000]:
            lex.lookup(word)
        self.assertEqual(lex.source_sha256, fingerprint)

    def test_reject_overwrite_without_running_benchmark(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "existing.json"
            path.write_text("unchanged", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                write(path)
            self.assertEqual(path.read_text(encoding="utf-8"), "unchanged")


if __name__ == "__main__":
    unittest.main()
