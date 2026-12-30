import json
from pathlib import Path
import shutil
import tempfile
import unittest
from experiments.verify_compound_qualification import audit
from experiments.verify_lexin_identity_receipts import audit_identity


class TestQualificationReceipts(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parents[1]/"experiments/compound_qualification_20261230"

    def test_receipt_only_audits(self):
        self.assertTrue(audit(self.root)["pass"])
        self.assertTrue(audit_identity(self.root)["pass"])

    def test_tampered_pair_delta_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"receipts"
            shutil.copytree(self.root,p)
            f=p/"editorial_score.json"
            data=json.loads(f.read_text())
            data["results"]["lexin_surface"]["positive_gained"]+=1
            f.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                audit(p)
            with self.assertRaises(ValueError):
                audit_identity(p)
