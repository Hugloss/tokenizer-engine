import copy
import json
from pathlib import Path
import tempfile
import unittest
from audit import audit, verify_receipt, verify_digests, sha, HERE
from benchmark import prepare
from fixture import make_rows


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared = prepare(make_rows())
        cls.receipt = json.loads((HERE/"receipt_056_seed0.json").read_text())

    def test_archive(self):
        self.assertEqual(audit(),81)

    def test_corrupt_prediction(self):
        r = copy.deepcopy(self.receipt)
        arm = r["tasks"]["activity"]["arms"]["full"]
        arm["prediction_indices"][0] = (arm["prediction_indices"][0]+1)%6
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_metric(self):
        r = copy.deepcopy(self.receipt)
        r["tasks"]["activity"]["arms"]["full"]["test"]["correct"] += 1
        with self.assertRaises(ValueError):
            verify_receipt(r,self.prepared)

    def test_corrupt_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root/"receipt.json"
            p.write_text("{}")
            manifest = {"source_sha256": {}, "receipt_sha256": {"receipt.json": sha(p)}}
            verify_digests(root,manifest)
            p.write_text("[]")
            with self.assertRaises(ValueError):
                verify_digests(root,manifest)

if __name__ == "__main__":
    unittest.main()
