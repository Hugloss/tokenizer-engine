"""Original EXP018 record integrity and negative/corruption controls."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from audit import audit, read_receipt


class ArchivedReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=read_receipt()

    def test_exact_published_original_and_independent_audit(self):
        result=audit(self.original)
        self.assertEqual((result['arms_checked'],result['pairs_checked']), (3,27))

    def test_mutated_archive_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fake.xz'
            p.write_bytes(b'not the original archive')
            with self.assertRaisesRegex(ValueError,'archive digest'):
                read_receipt(p)

    def test_mutating_nonmedian_timing_is_rejected(self):
        data=deepcopy(self.original)
        data['arms'][0]['paired_timings'][0]['legacy_ns'] += 1
        with self.assertRaisesRegex(ValueError,'per-pair digest'):
            audit(data,check_files=False,check_graphs=False)

    def test_claiming_better_sparse_result_rejected(self):
        data=deepcopy(self.original)
        data['arms'][0]['summary']['new_is_slower']=False
        with self.assertRaisesRegex(ValueError,'summary arithmetic'):
            audit(data,check_files=False,check_graphs=False)

    def test_missing_arm_and_wrong_source_rejected(self):
        data=deepcopy(self.original)
        data['arms'].pop()
        with self.assertRaisesRegex(ValueError,'missing experiment arm'):
            audit(data,check_files=False,check_graphs=False)
        data=deepcopy(self.original)
        data['source_commit']='f'*40
        with self.assertRaisesRegex(ValueError,'source pin'):
            audit(data,check_files=False,check_graphs=False)

    def test_reordered_timing_pairs_are_rejected(self):
        data=deepcopy(self.original)
        data['arms'][2]['paired_timings'][3]['order']='legacy,new'
        with self.assertRaisesRegex(ValueError,'paired order'):
            audit(data,check_files=False,check_graphs=False)

    def test_false_model_promotion_and_environment_rejected(self):
        for path,value in (('model_fits',1),('natural_swedish_scores',1),('python_hash_seed','invalid')):
            data=deepcopy(self.original)
            data[path]=value
            with self.subTest(path=path),self.assertRaises(ValueError):
                audit(data,check_files=False,check_graphs=False)


if __name__=='__main__':
    unittest.main()
