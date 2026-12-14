"""EXP012 source-frozen evidence corruption and adaptive-choice tests."""
import copy
from pathlib import Path
import tempfile
import unittest

from audit import ROOT,audit,unpacked_receipt,verify_document


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=unpacked_receipt()

    def test_exact_archive_and_all_comparisons_reconcile(self):
        outcome=audit()
        self.assertEqual(outcome["fits"],8)
        self.assertEqual(outcome.get("word_observations",outcome.get("observations")),4584)
        delta=outcome.get("primary_test_deltas",outcome.get("deltas"))
        self.assertEqual(delta["bpe_512"],-7)
        self.assertEqual(delta["bpe_384"],3)

    def test_archive_byte_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)/"receipt_012.packed.json.xz"
            raw=bytearray((ROOT/"receipt_012.packed.json.xz").read_bytes())
            raw[-1]^=1
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                audit(path)

    def test_false_source_or_train_budget_rejected(self):
        d=copy.deepcopy(self.doc)
        d["source_sha256"]["src/tokenizer_engine/compounds.py"]="0"*64
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["fits"][0]["training"]["original_utf8_bytes"]=0
        with self.assertRaises(ValueError):
            verify_document(d)

    def test_missing_or_duplicated_fit_rejected(self):
        d=copy.deepcopy(self.doc)
        d["fits"].pop()
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["fits"][0]["policy"]=d["fits"][1]["policy"]
        with self.assertRaises(ValueError):
            verify_document(d)

    def test_adaptive_illegal_selection_or_byte_failure_rejected(self):
        d=copy.deepcopy(self.doc)
        row=next(x for x in d["per_row"] if x["mode"]=="adaptive" and x["selected_route"]=="components")
        row["tokens"]+=1
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["per_row"][0]["round_trip"]=False
        with self.assertRaises(ValueError):
            verify_document(d)

    def test_forged_test_token_result_rejected(self):
        d=copy.deepcopy(self.doc)
        d["comparisons"][0]["hybrid_vs_raw"]["right_minus_left"]=999
        with self.assertRaises(ValueError):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["fits"][0]["metrics"]["test"]["whole"]["tokens_total"]+=1
        with self.assertRaises(ValueError):
            verify_document(d)


if __name__=="__main__":
    unittest.main()
