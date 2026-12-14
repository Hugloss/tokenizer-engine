"""Independent negative controls for the EXP006 receipt auditor."""

import copy
import json
from pathlib import Path
import tempfile
import unittest
import lzma

from audit import ROOT, RECEIPT_SHA256, audit, verify_document


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(lzma.decompress((ROOT / 'receipt_006.json.xz').read_bytes()))

    def test_exact_frozen_receipt_and_source_pass(self):
        data = audit()
        self.assertEqual(len(data), 5)
        self.assertEqual(data['ends']['correct'], 48)
        self.assertEqual(data['all']['correct'], 143)
        self.assertEqual(data['char_tfidf']['correct'], 144)

    def test_archive_byte_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            target = Path(dirname) / 'receipt_006.json.xz'
            raw = bytearray((ROOT / 'receipt_006.json.xz').read_bytes())
            raw[-1] ^= 1
            target.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'archive SHA-256 mismatch'):
                audit(target)

    def test_incomplete_or_duplicate_grid_rejected(self):
        for mutation in ('missing', 'duplicate'):
            doc = copy.deepcopy(self.doc)
            if mutation == 'missing':
                doc['runs'].pop()
            else:
                doc['runs'][0]['arm'] = doc['runs'][1]['arm']
            with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, 'fit grid|arm'):
                verify_document(doc)

    def test_metric_denominator_and_loss_forgery_rejected(self):
        for mutation in ('n', 'correct', 'log_loss'):
            doc = copy.deepcopy(self.doc)
            metric = doc['runs'][1]['metrics']['test']['by_count']['3']
            if mutation == 'n':
                metric['n'] += 1
            elif mutation == 'correct':
                metric['correct'] -= 1
            else:
                metric['log_loss'] += 1.0
            with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, 'denominator|inconsistency|reconcile'):
                verify_document(doc)

    def test_wrong_source_and_training_labels_rejected(self):
        doc = copy.deepcopy(self.doc)
        doc['source_sha256']['fixture.py'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'source hashes'):
            verify_document(doc)
        doc = copy.deepcopy(self.doc)
        doc['runs'][0]['training_labels_shuffled'] = True
        with self.assertRaisesRegex(ValueError, 'negative-control'):
            verify_document(doc)


if __name__ == '__main__':
    unittest.main()
