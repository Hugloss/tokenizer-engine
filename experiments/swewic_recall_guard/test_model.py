"""WSD015: synthetic source identities and real-evaluator arithmetic controls.

No publisher ZIP, original sentence or TEST label is accessed in tests.
"""

from dataclasses import replace
import hashlib
import json
import unittest

from experiments.swewic_char_context.model import CharContextCompiler
from experiments.swewic_prediction.baselines import ContextFeatureCompiler
from experiments.swewic_evaluation.source_preflight import read_jsonl
from experiments.swewic_recall_guard.evaluate import (
    BASELINE_CUTOFF, MAX_DEV_ACCURACY_LOSS,
    MIN_DEV_NEGATIVE_CORRECT, MIN_DEV_TRUE_POSITIVE_GAIN, THRESHOLDS,
    _confusion, _paired, _traces,
)
from tokenizer_engine.recall_guard import choose_guarded_recall


def focus(text, token="bilade"):
    offset = text.index(token)
    return {
        "context": text,
        "word": {"text": token, "location": {
            "start": offset, "stop": offset + len(token)}},
    }


def pair(first, second, same):
    return {
        "first": focus(first), "second": focus(second),
        "label": "same_sense" if same else "different_sense",
        "meta": {"publisher_private_gold_proxy": "NOT_USED"},
    }


def build(split, items):
    data = "".join(json.dumps(p, ensure_ascii=False) + "\n"
                   for p in items).encode("utf-8")
    return read_jsonl(data, split=split,
                      expected_sha256=hashlib.sha256(data).hexdigest(),
                      expected_count=len(items))


class RecallWSD015Tests(unittest.TestCase):
    def setUp(self):
        self.train = build("train", [
            pair("Jag bilade till Norge.", "Vi bilade genom Sverige.", True),
            pair("Jag bilade upp golvet.", "Vi bilade ner till Italien.", False),
            pair("Åsa bilade till Åbo.", "De bilade till Malmö.", True),
            pair("Hon bilade sönder muren.", "Vi bilade genom skogen.", False),
        ])
        self.dev = build("dev", [
            pair("Jag bilade till Oslo.", "Vi bilade ner till Europa.", True),
            pair("Jag bilade upp källargolvet.", "Vi bilade till Åbo.", False),
            pair("Åsa bilade till Umeå.", "De bilade till Finland.", True),
            pair("Vi bilade sönder väggen.", "Hon bilade genom Sverige.", False),
        ])

    def test_feature_reuse_and_train_only_identity_on_dev(self):
        words = ContextFeatureCompiler(self.train)
        chars = CharContextCompiler(self.train, words)
        original = dict(chars.idf)
        scores = tuple(chars.score_pair(case) for case in self.dev.cases)
        self.assertEqual(len(scores), 4)
        self.assertTrue(all(0 <= score <= 1 for score in scores))
        self.assertEqual(chars.feature_inventory_sha256,
                         CharContextCompiler(self.train, words).feature_inventory_sha256)
        self.assertEqual(dict(chars.idf), original)
        self.assertNotIn("publisher_private_gold_proxy", str(chars.idf))
        for case in self.dev.cases:
            changed = replace(case, gold_same=not case.gold_same)
            self.assertEqual(chars.score_pair(case), chars.score_pair(changed))
        with self.assertRaisesRegex(ValueError, "DEV scope"):
            choose_guarded_recall(
                zip(scores, (c.gold_same for c in self.dev.cases)),
                scope="test", source_sha256=self.dev.source_sha256,
                thresholds=THRESHOLDS, baseline_cutoff=BASELINE_CUTOFF,
                min_negative_correct=MIN_DEV_NEGATIVE_CORRECT,
                max_correct_loss=MAX_DEV_ACCURACY_LOSS,
                min_true_positive_gain=MIN_DEV_TRUE_POSITIVE_GAIN,
            )

    def test_confusion_reports_recall_specificity_and_f_scores(self):
        cases = self.dev.cases  # 2 same, 2 different
        result = _confusion(cases, (True, False, False, False))
        self.assertEqual((result["tp"], result["tn"],
                          result["fp"], result["fn"]), (1, 2, 0, 1))
        self.assertEqual(result["true_positive_recall"], .5)
        self.assertEqual(result["negative_specificity"], 1.)
        self.assertEqual(result["precision_same"], 1.)
        self.assertEqual(result["balanced_accuracy"], .75)
        self.assertEqual(result["f1_same"], 2 / 3)
        self.assertAlmostEqual(result["f2_same"], 5 / 9)
        self.assertEqual(result["correct"], 3)
        with self.assertRaises(ValueError):
            _confusion(cases, (True,))

    def test_paired_results_use_identical_case_id_and_gold(self):
        cases = self.dev.cases
        controls = {
            "baseline": (True, False, False, False),
            "guarded": (True, True, True, False),
        }
        original = _paired(cases, controls, scope="WSD015:synthetic")
        self.assertEqual(original["total"], 4)
        self.assertEqual(original["baseline_only_correct"], 1)
        self.assertEqual(original["guarded_only_correct"], 1)
        self.assertEqual(original["guarded_minus_baseline_correct"], 0)
        self.assertEqual(original["discordant"], 2)
        self.assertEqual(original["two_sided_exact_p"], 1)

    def test_archived_dev_scores_but_no_test_raw_scores(self):
        cases = self.dev.cases
        choices = {"baseline": (True, False, True, False),
                   "guarded": (True, True, True, False)}
        dev = _traces(cases, (.1, .2, .3, .4), choices, split="dev")
        test_rows = _traces(cases, None, choices, split="dev")
        self.assertEqual(len(dev), 4)
        self.assertTrue(all("dev_score" in x for x in dev))
        self.assertTrue(all("dev_score" not in x for x in test_rows))
        self.assertTrue(all(set(x["decisions"]) == {"baseline", "guarded"} for x in dev))
        self.assertTrue(all("context" not in x and "meta" not in x for x in dev))
        with self.assertRaises(ValueError):
            _traces(cases, (.1,), choices, split="dev")
        with self.assertRaisesRegex(ValueError, "split identity"):
            _traces(cases, None, choices, split="test")


if __name__ == "__main__":
    unittest.main()
