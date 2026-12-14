"""Finite-state original benchmark receipt corruption and replay tests."""

import json
import lzma
from pathlib import Path
import unittest

from audit import audit_file, audit_bytes
import accounting
import benchmark
import forward
import tokenizer_engine.utf8 as codec

RECEIPT=Path(__file__).with_name('receipt_013.json.xz')
SOURCES={'accounting.py':Path(accounting.__file__),
         'benchmark.py':Path(benchmark.__file__),
         'forward.py':Path(forward.__file__),
         'utf8.py':Path(codec.__file__)}

class FrozenEvidenceTests(unittest.TestCase):
    def test_exact_original_receipt_and_source_replay(self):
        result=audit_file(RECEIPT)
        self.assertTrue(result['verified'])
        self.assertEqual((result['paths'],result['pairs']),(28657,9))

    def test_packed_single_bit_corruption_rejected(self):
        data=bytearray(RECEIPT.read_bytes())
        data[100]^=1
        with self.assertRaises(ValueError):
            audit_bytes(bytes(data),SOURCES)

    def test_validly_recompressed_forged_speedup_rejected(self):
        altered=json.loads(lzma.decompress(RECEIPT.read_bytes()))
        altered['result']['timing_summary']['hot_paired_ratio']['median']*=10
        packed=lzma.compress(json.dumps(altered).encode())
        with self.assertRaises(ValueError):
            audit_bytes(packed,SOURCES)

    def test_second_archive_stream_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes()+RECEIPT.read_bytes(),SOURCES)

    def test_missing_source_manifest_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes(),{'benchmark.py':SOURCES['benchmark.py']})

    def test_wrong_source_file_content_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes(),{**SOURCES,'forward.py':RECEIPT})


if __name__=='__main__':
    unittest.main()
