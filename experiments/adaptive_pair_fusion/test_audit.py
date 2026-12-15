import copy
import json
from pathlib import Path
import tempfile
import unittest
from audit import audit,verify_receipt,verify_digests,HERE
from benchmark import prepare
from collision import diagnose
from fixture import make_rows


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared=prepare(make_rows())
        cls.receipt=json.loads((HERE/"receipt_057_seed0.json").read_text())

    def test_archive(self):
        self.assertEqual(audit(),33)

    def test_corrupt_prediction(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["gate"]["predictions"][0]^=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_weights(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["gate"]["weights"][0][0]=2.
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_pair(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["gate"]["paired_vs_fixed"]["corrected"]+=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"a";p.write_text("bad")
            with self.assertRaises(ValueError):
                verify_digests(root,{"source_sha256":{},"receipt_sha256":{"a":"0"*64}})

    def test_collision_bound(self):
        d=diagnose(self.receipt["metadata"])
        self.assertEqual(d["deterministic_max_correct"],91)
        self.assertEqual(d["unavoidable_errors"],5)
        self.assertEqual(d["mixed_label_vectors"],2)
        self.assertEqual(d["rows_in_mixed_vectors"],10)

if __name__=="__main__":
    unittest.main()
