"""EXP009 independent receipt corruption controls."""

import copy
from pathlib import Path
import tempfile
import unittest

from audit import ROOT, audit, unpacked_receipt, verify_document


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=unpacked_receipt()

    def test_exact_packed_reconstruction_and_metrics(self):
        outcome=audit()
        self.assertEqual(outcome["ranked"]["test"]["correct"],80)
        self.assertEqual(outcome["conservative"]["test"]["correct"],80)
        self.assertEqual(outcome["conservative"]["test"]["abstained"],48)

    def test_corrupted_archive_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)/"receipt_009.packed.json.xz"
            raw=bytearray((ROOT/"receipt_009.packed.json.xz").read_bytes())
            raw[-1]^=1
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError,"packed evidence digest"):
                audit(path)

    def test_missing_and_duplicate_rows_rejected(self):
        for modification in ("missing","duplicate"):
            d=copy.deepcopy(self.doc)
            if modification=="missing":d["per_row"].pop()
            else:d["per_row"].append(d["per_row"][0])
            with self.subTest(modification=modification),self.assertRaisesRegex(ValueError,"duplicate|incomplete"):
                verify_document(d)

    def test_wrong_hidden_intent_or_abstention_rejected(self):
        d=copy.deepcopy(self.doc)
        d["per_row"][0]["gold_cuts"]=[-1]
        with self.assertRaisesRegex(ValueError,"authored label"):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        row=next(x for x in d["per_row"] if x["arm"]=="conservative" and x["group"]=="collision_simplex")
        row["abstained"]=False
        with self.assertRaisesRegex(ValueError,"abstention"):
            verify_document(d)

    def test_fake_metric_or_source_rejected(self):
        d=copy.deepcopy(self.doc)
        d["metrics"]["ranked"]["test"]["correct"]=0
        with self.assertRaisesRegex(ValueError,"metric count"):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["source_sha256"]["src/tokenizer_engine/compounds.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"source"):
            verify_document(d)


if __name__=="__main__":unittest.main()
