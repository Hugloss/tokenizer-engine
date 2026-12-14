"""Independent negative controls for exact EXP015 evidence validation."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from audit import check_evidence, read_receipt


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = read_receipt()

    def test_exact_published_receipt_is_verified(self):
        self.assertEqual(check_evidence(self.original)['timing_pairs_verified'],36)

    def test_compressed_receipt_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'corrupt.json.xz'
            p.write_bytes(b'not an XZ receipt')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                read_receipt(p)

    def test_per_pair_timing_mutation_is_rejected(self):
        data=deepcopy(self.original)
        data['arms'][1]['paired_timings'][4]['scan_ns']*=10
        with self.assertRaisesRegex(ValueError,'per-pair digest mismatch'):
            check_evidence(data,verify_files=False)

    def test_path_count_forgery_is_rejected(self):
        data=deepcopy(self.original)
        data['arms'][2]['sum_exact_path_counts']+=1
        with self.assertRaisesRegex(ValueError,'path_counts'):
            check_evidence(data,verify_files=False)

    def test_affinity_and_source_substitution_rejected(self):
        for field,value in (('affinity',[0]),('source_commit','f'*40)):
            data=deepcopy(self.original)
            data[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                check_evidence(data,verify_files=False)

    def test_invalid_small_vocabulary_claim_rejected(self):
        data=deepcopy(self.original)
        data['arms'][0]['summary']['break_even_words']=1
        with self.assertRaisesRegex(ValueError,'summary arithmetic'):
            check_evidence(data,verify_files=False)

    def test_removed_arm_and_timing_order_fails(self):
        data=deepcopy(self.original)
        data['arms'].pop()
        with self.assertRaisesRegex(ValueError,'missing'):
            check_evidence(data,verify_files=False)
        data=deepcopy(self.original)
        data['arms'][2]['paired_timings'][1]['order']='scan,reused'
        with self.assertRaisesRegex(ValueError,'alternating'):
            check_evidence(data,verify_files=False)


if __name__=='__main__':
    unittest.main()
