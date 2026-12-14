"""EXP020 preservation checks for negative timings and changed source evidence."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from audit import check_record, read_receipt


class EvidenceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=read_receipt()

    def test_complete_source_and_timings_replay(self):
        check=check_record(self.original)
        self.assertEqual((check['policy_word_comparisons'],check['original_paired_timings']),
                         (576,27))

    def test_bad_compressed_object_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fake.xz';p.write_bytes(b'fake content')
            with self.assertRaisesRegex(ValueError,'packed receipt digest'):
                read_receipt(p)

    def test_nonmedian_pair_change_rejected(self):
        data=deepcopy(self.original)
        data['arms'][0]['paired_timings'][0]['rerank_ns']+=1
        with self.assertRaisesRegex(ValueError,'raw observations changed'):
            check_record(data,verify_files=False,verify_graphs=False)

    def test_initial_build_cost_change_rejected_even_if_medians_unchanged(self):
        data=deepcopy(self.original)
        data['arms'][0]['summary']['source_build_once_ns_per_64']+=1
        with self.assertRaisesRegex(ValueError,'raw observations changed'):
            check_record(data,verify_files=False,verify_graphs=False)

    def test_negative_cost_falsification_rejected(self):
        data=deepcopy(self.original)
        data['arms'][0]['summary']['rerank_relative_speed']=1000.0
        with self.assertRaisesRegex(ValueError,'timing arithmetic'):
            check_record(data,verify_files=False,verify_graphs=False)

    def test_bad_source_or_policy_rejected(self):
        for key in ('source_commit','policies'):
            data=deepcopy(self.original)
            if key=='source_commit':data[key]='f'*40
            else:data[key][1]['split_penalty']+=0.1
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_record(data,verify_files=False,verify_graphs=False)

    def test_dropped_arm_and_wrong_pair_order_rejected(self):
        data=deepcopy(self.original);data['arms'].pop()
        with self.assertRaisesRegex(ValueError,'missing experiment arm'):
            check_record(data,verify_files=False,verify_graphs=False)
        data=deepcopy(self.original)
        data['arms'][2]['paired_timings'][3]['order']='recompile,rerank'
        with self.assertRaisesRegex(ValueError,'wrong timing order'):
            check_record(data,verify_files=False,verify_graphs=False)

    def test_model_promotion_and_cpu_affinity_falsification_rejected(self):
        for key,value in (('model_fits',1),('cpu_affinity',[0]),('hash_seed','wrong')):
            data=deepcopy(self.original);data[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_record(data,verify_files=False,verify_graphs=False)


if __name__=='__main__':
    unittest.main()
