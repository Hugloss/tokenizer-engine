"""EXP007 receipt integrity and negative controls."""

import copy
import json
import lzma
from pathlib import Path
import tempfile
import unittest
from audit import ROOT, audit, verify_document


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads(lzma.decompress((ROOT/'receipt_007.json.xz').read_bytes()))

    def test_receipt_reconciles(self):
        s=audit()
        self.assertEqual(s['boundary']['learned']['exact'],122)
        self.assertEqual(s['task']['learned']['correct'],140)

    def test_archive_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)/'receipt_007.json.xz'
            data=bytearray((ROOT/'receipt_007.json.xz').read_bytes())
            data[-4] ^= 1
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError,'archive digest'):
                audit(path)

    def test_missing_arm_and_source_change_rejected(self):
        d=copy.deepcopy(self.doc)
        d['boundary']['test'].pop('learned_raw')
        with self.assertRaisesRegex(ValueError,'metric arm'):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d['source_sha256']['learned_boundaries/benchmark.py']='0'*64
        with self.assertRaisesRegex(ValueError,'source identity'):
            verify_document(d)

    def test_wrong_boundary_counts_rejected(self):
        d=copy.deepcopy(self.doc)
        d['boundary']['test']['learned']['by_count']['3']['tp'] += 1
        with self.assertRaisesRegex(ValueError,'boundary count|metric inconsistency'):
            verify_document(d)

    def test_wrong_task_accuracy_and_loss_rejected(self):
        for mutation in ('correct','log_loss'):
            d=copy.deepcopy(self.doc)
            cell=d['task']['test']['oracle']['3']
            if mutation=='correct':cell['correct']-=1
            else:cell['log_loss']+=1
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,'task accuracy|count/loss'):
                verify_document(d)


if __name__=='__main__':
    unittest.main()
