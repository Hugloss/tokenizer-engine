"""EXP012 source-frozen evidence corruption and adaptive-choice tests."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from audit import ROOT,RAW_BYTES,RAW_SHA256,audit,route_decomposition,unpacked_receipt,verify_document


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

    def test_original_bytes_and_complete_test_decomposition(self):
        raw=json.dumps(self.doc,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()+b"\n"
        self.assertEqual(len(raw),RAW_BYTES)
        self.assertEqual(RAW_BYTES,1380384)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),RAW_SHA256)
        expected={
            ("bpe",384): (215,211,222,218),
            ("bpe",512): (198,194,194,191),
            ("unigram",384): (338,338,336,336),
            ("unigram",512): (338,338,336,336)}
        for (family,cap), values in expected.items():
            totals=[]
            for policy,mode in (("raw","whole"),("raw","adaptive"),
                                ("hybrid","whole"),("hybrid","adaptive")):
                rows=[r for r in self.doc["per_row"]
                      if r["family"]==family and r["cap"]==cap
                      and r["policy"]==policy and r["mode"]==mode
                      and r["split"]=="test"]
                self.assertEqual(len(rows),93)
                totals.append(sum(r["tokens"] for r in rows))
            self.assertEqual(tuple(totals),values)

    def test_public_decomposition_rejects_bad_rows(self):
        totals=route_decomposition(self.doc)
        self.assertEqual(totals["bpe_512"]["raw_adaptive"],194)
        self.assertEqual(totals["bpe_384"]["hybrid_whole"],222)
        with self.assertRaises(ValueError):
            route_decomposition(self.doc, split="train")
        d=copy.deepcopy(self.doc)
        row=next(x for x in d["per_row"] if x["split"]=="test"
                 and x["family"]=="bpe" and x["cap"]==512
                 and x["policy"]=="raw" and x["mode"]=="adaptive")
        row["source_id"]="forged"
        with self.assertRaises(ValueError):
            route_decomposition(d)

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
