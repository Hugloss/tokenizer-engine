import copy
import json
import unittest
from audit import audit,verify_receipt,HERE
from experiment import make_rows,prepare


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared=prepare(make_rows())
        cls.receipt=json.loads((HERE/"receipt_059_seed0.json").read_text())

    def test_archive(self):
        self.assertEqual(audit(),12)

    def test_corrupt_prediction(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["signed_role"]["predictions"][0]^=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_score(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["role"]["test"]["correct"]+=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_pair(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["order"]["paired_vs_bag"]["regressed"]+=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_collision_measurements(self):
        b=self.prepared[2]["bounds"]
        self.assertEqual([b[a]["max_correct"] for a in ("bag","order","role","signed_role")],[72,84,132,132])

if __name__=="__main__":
    unittest.main()
