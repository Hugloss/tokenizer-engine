"""EXP011 receipt tamper/replay tests, no model fits or downloaded corpora."""

import json
import lzma
from pathlib import Path
import unittest

from audit import audit_bytes, audit_file
import accounting
import benchmark
import tokenizer_engine.utf8 as codec

RECEIPT=Path(__file__).with_name('receipt_011.json.xz')
SOURCES={'accounting.py':Path(accounting.__file__),
         'benchmark.py':Path(benchmark.__file__),
         'utf8.py':Path(codec.__file__)}

class EvidenceTests(unittest.TestCase):
    def test_exact_frozen_receipt_and_source_replay(self):
        result=audit_file(RECEIPT)
        self.assertTrue(result['verified'])
        self.assertEqual(result['toy_conditions'],6)
        self.assertEqual(result['trained_models'],0)

    def test_packed_bitflip_rejected(self):
        data=bytearray(RECEIPT.read_bytes())
        data[len(data)//2]^=1
        with self.assertRaises(ValueError):
            audit_bytes(bytes(data),source_paths=SOURCES)

    def test_losslessly_recompressed_content_forgery_rejected(self):
        obj=json.loads(lzma.decompress(RECEIPT.read_bytes()))
        obj['result']['uniform_overlapping']['canonical_minus_exact_bpb']=999
        forged=lzma.compress(json.dumps(obj,sort_keys=True).encode())
        with self.assertRaises(ValueError):
            audit_bytes(forged,source_paths=SOURCES)

    def test_appended_second_stream_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes()+RECEIPT.read_bytes(),source_paths=SOURCES)

    def test_missing_source_path_rejected(self):
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes(),source_paths={
                'accounting.py':SOURCES['accounting.py'],
                'benchmark.py':SOURCES['benchmark.py']})

    def test_source_file_replacement_rejected(self):
        wrong={**SOURCES,'accounting.py':RECEIPT}
        with self.assertRaises(ValueError):
            audit_bytes(RECEIPT.read_bytes(),source_paths=wrong)


if __name__ == '__main__':
    unittest.main()
