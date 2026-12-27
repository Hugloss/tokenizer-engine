"""G2 thin-slice tests on authored fixtures only."""
from pathlib import Path
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from experiments.downstream_thin_slice.benchmark import contract_predict, learn_heads, run, whole_word_predict
from experiments.downstream_thin_slice.fixture import LEXICON, TEST, TRAIN
from tokenizer_engine.compounds import CompoundTokenizer


class ThinSliceTest(unittest.TestCase):
    def test_test_surfaces_are_novel(self):
        self.assertTrue(set(s for s, _ in TEST).isdisjoint(
            {s for s, _ in TRAIN}))

    def test_whole_word_abstains_on_novel(self):
        self.assertIsNone(whole_word_predict(dict(TRAIN), TEST[0][0]))

    def test_contract_predict_reads_head_category(self):
        tokenizer = CompoundTokenizer(LEXICON, allow_s=True)
        surface, gold = TEST[0]
        self.assertEqual(contract_predict(tokenizer, surface, learn_heads(tokenizer, TRAIN)), gold)

    def test_head_predictions_require_training_evidence(self):
        tokenizer = CompoundTokenizer(LEXICON, allow_s=True)
        self.assertIsNone(contract_predict(tokenizer, TEST[0][0], {}))
        with self.assertRaises(ValueError):
            learn_heads(tokenizer, [TRAIN[0], (TRAIN[0][0], "different")])

    def test_benchmark_reports_both_arms(self):
        results = run()
        self.assertEqual(set(results), {"whole_word", "contract_spans"})
        self.assertEqual(results["whole_word"]["coverage"], 0.0)
        self.assertGreater(results["contract_spans"]["coverage"], 0.0)

    def test_receipt_replays(self):
        path = Path(__file__).with_name("receipt_G2.json")
        self.assertEqual(run(), json.loads(path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
