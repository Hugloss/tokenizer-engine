"""EXP010 original-receipt and metric-corruption controls."""
import copy
from pathlib import Path
import tempfile
import unittest

from audit import ROOT, audit, unpacked_receipt, verify_document


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=unpacked_receipt()

    def test_exact_frozen_archive_and_comparisons_pass(self):
        observed=audit()
        self.assertEqual(observed["fits"] if "fits" in observed else observed["runs"],8)
        self.assertEqual(observed["test_token_deltas"]["bpe_384"],157)
        self.assertEqual(observed["test_token_deltas"]["bpe_512"],171)
        self.assertEqual(observed["test_token_deltas"]["unigram_384"],217)

    def test_corrupted_archive_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)/"receipt_010.packed.json.xz"
            raw=bytearray((ROOT/"receipt_010.packed.json.xz").read_bytes())
            raw[-1]^=1
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError,"packed receipt digest"):
                audit(path)

    def test_incomplete_or_duplicate_fit_rejected(self):
        for mutation in ("missing","duplicate"):
            d=copy.deepcopy(self.doc)
            if mutation=="missing":d["results"].pop()
            else:d["results"][0]["policy"]=d["results"][1]["policy"]
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,"fit"):
                verify_document(d)

    def test_false_word_metrics_or_token_counts_rejected(self):
        for mutation in ("tokens","metric"):
            d=copy.deepcopy(self.doc)
            if mutation=="tokens":d["per_row"][0]["tokens"]+=1
            else:d["results"][0]["metrics"]["test"]["tokens_total"]+=1
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,"metric"):
                verify_document(d)

    def test_source_and_training_budget_forgery_rejected(self):
        d=copy.deepcopy(self.doc)
        d["source_sha256"]["src/tokenizer_engine/compounds.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"source"):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d["results"][0]["training"]["original_utf8_bytes"]=0
        with self.assertRaisesRegex(ValueError,"training"):
            verify_document(d)


if __name__=="__main__":unittest.main()
