"""EXP011 receipt corruption controls; no model training."""
import copy
from pathlib import Path
import tempfile
import unittest

from audit import ROOT, audit, unpacked_receipt, verify_document


class ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=unpacked_receipt()

    def test_exact_packed_archive_reconciles(self):
        actual=audit()
        self.assertEqual(actual["fits"],8)
        self.assertEqual(actual.get("records",actual.get("word_observations")),2292)
        delta=actual.get("test_pairs",actual.get("test_deltas"))
        self.assertEqual(len(delta),4)

    def test_corrupted_archive_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)/"receipt_011.packed.json.xz"
            raw=bytearray((ROOT/"receipt_011.packed.json.xz").read_bytes())
            raw[-1]^=1
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                audit(path)

    def test_missing_or_duplicate_fit_rejected(self):
        d=copy.deepcopy(self.doc)
        d["fits"].pop()
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["fits"][0]["policy"]=d["fits"][1]["policy"]
        with self.assertRaises(ValueError):
            verify_document(d)

    def test_forged_per_word_tokens_or_decoder_rejected(self):
        for what in ("tokens","round_trip"):
            d=copy.deepcopy(self.doc)
            if what=="tokens":
                d["per_row"][0]["tokens"]+=1
            else:
                d["per_row"][0]["round_trip"]=False
            with self.subTest(what=what),self.assertRaises(ValueError):
                verify_document(d)

    def test_wrong_source_and_training_budget_rejected(self):
        d=copy.deepcopy(self.doc)
        d["source_sha256"]["src/tokenizer_engine/compounds.py"]="0"*64
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["fits"][0]["training"]["original_word_utf8_bytes"]=0
        with self.assertRaises(ValueError):
            verify_document(d)

    def test_wrong_comparison_sign_or_cohort_rejected(self):
        d=copy.deepcopy(self.doc)
        d["comparisons"][0]["same_model_inference"]["right_minus_left"]=999
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["fits"][0]["metrics"]["test"]["tokens_total"]+=1
        with self.assertRaises(ValueError):
            verify_document(d)


if __name__=="__main__":
    unittest.main()
