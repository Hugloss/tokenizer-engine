import copy
import json
from pathlib import Path
import tempfile
import unittest
from audit import audit,verify_receipt,verify_digests,HERE
from benchmark import prepare
from fixture import make_rows,legacy_rows


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared=prepare(make_rows(),legacy_rows())
        cls.receipt=json.loads((HERE/"receipt_058_seed0.json").read_text())

    def test_archive(self):
        self.assertEqual(audit(),33)

    def test_corrupt_prediction(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["rich"]["evaluations"]["legacy"]["predictions"][0]^=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_metric(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["rich"]["evaluations"]["test"]["score"]["correct"]+=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_pair(self):
        r=copy.deepcopy(self.receipt)
        r["arms"]["rich"]["evaluations"]["legacy"]["paired_vs_scalar"]["corrected"]+=1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"a";p.write_text("bad")
            with self.assertRaises(ValueError):
                verify_digests(root,{"source_sha256":{},"receipt_sha256":{"a":"0"*64}})

    def test_collision_measurements(self):
        doc=self.prepared[2]["evaluations"]
        self.assertEqual(doc["test"]["collision_bound"]["scalar"]["max_correct"],115)
        self.assertEqual(doc["test"]["collision_bound"]["rich_input"]["max_correct"],120)
        self.assertEqual(doc["legacy"]["collision_bound"]["scalar"]["max_correct"],91)
        self.assertEqual(doc["legacy"]["collision_bound"]["rich_input"]["max_correct"],95)

if __name__=="__main__":
    unittest.main()
