"""WSD006 frozen-feature training/evaluation unit controls (synthetic only)."""

from dataclasses import replace
import hashlib
import json
import unittest

from experiments.swewic_evaluation.source_preflight import read_jsonl
from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, choose_selective_margin, choose_threshold,
    fit_logistic,
)
from experiments.swewic_prediction.run_real import _decisions, _metrics


def focus(context, term="bilade"):
    index = context.index(term)
    return {
        "context": context,
        "word": {"text": term,
                 "location": {"start": index, "stop": index+len(term)}}
    }


def row(a, b, same):
    return {"first": focus(a), "second": focus(b),
            "label": "same_sense" if same else "different_sense",
            "meta": {"oracle_sense": "IGNORE_THIS_FOR_INPUT"}}


def synthetic(split, items):
    raw = "".join(json.dumps(item, ensure_ascii=False)+"\n"
                  for item in items).encode("utf-8")
    return read_jsonl(raw, split=split,
                      expected_sha256=hashlib.sha256(raw).hexdigest(),
                      expected_count=len(items))


class RealBaselineAlgorithmTests(unittest.TestCase):
    def setUp(self):
        self.train = synthetic("train", [
            row("Jag bilade till Europa.", "Vi bilade genom Sverige.", True),
            row("Jag bilade upp golvet.", "Vi bilade till Europa.", False),
            row("Åsa bilade ner till Italien.", "Vi bilade upp golvet.", False),
            row("Vi bilade ner till Åbo.", "De bilade till Norge.", True),
        ])
        self.dev = synthetic("dev", [
            row("Jag bilade till Paris.", "Vi bilade upp golvet.", False),
            row("Hon bilade ner till Åbo.", "Vi bilade genom Finland.", True),
        ])

    def test_single_cached_word_window_and_source_identity(self):
        model = ContextFeatureCompiler(self.train)
        sample = self.train.cases[0]
        before = len(model.prepared_contexts)
        first = model.context_features(sample.first)
        second = model.context_features(sample.first)
        self.assertIs(first, second)
        self.assertEqual(len(model.prepared_contexts), before)
        self.assertTrue(first.right)
        self.assertFalse("bilade" in first.combined)
        self.assertEqual(first.left[-1], "jag")
        self.assertEqual(first.right[0], "till")
        self.assertEqual(model.train_source_sha256, self.train.source_sha256)
        self.assertEqual(len(model.feature_inventory_sha256), 64)
        with self.assertRaises(TypeError):
            model.prepared_contexts["tampered"] = None
        with self.assertRaises(TypeError):
            model.idf["TAMPER"] = 999

    def test_fixed_seven_features_and_excluded_oracle_metadata(self):
        model = ContextFeatureCompiler(self.train)
        x = model.pair_features(self.train.cases[0])
        self.assertEqual(len(x), 7)
        self.assertEqual(x[0], 1)
        self.assertTrue(all(0 <= v <= 1 for v in x))
        self.assertFalse("IGNORE_THIS_FOR_INPUT" in model.idf)
        self.assertEqual(x, model.pair_features(self.train.cases[0]))

    def test_train_only_vocab_and_deterministic_full_batch_fit(self):
        comp = ContextFeatureCompiler(self.train)
        original = dict(comp.idf)
        pred = fit_logistic(self.train, comp)
        again = fit_logistic(self.train, comp)
        self.assertEqual(pred.weights, again.weights)
        self.assertEqual(len(pred.weights), 8)
        self.assertEqual(pred.train_source_sha256, self.train.source_sha256)
        self.assertTrue(0 < pred.predict_proba(comp.pair_features(
            self.train.cases[0])) < 1)
        # Parsing/caching a distinct dev word cannot change train IDF.
        comp.pair_features(self.dev.cases[0])
        self.assertEqual(dict(comp.idf), original)
        with self.assertRaises(ValueError):
            fit_logistic(self.dev, comp)

    def test_fixed_dev_only_threshold_grid(self):
        threshold, accuracy = choose_threshold(self.dev, (0.6, 0.9),
                                               grid=(0.5, 0.7, 0.9))
        # gold dev = [False, True]; a high threshold beats a low cutoff.
        self.assertEqual(threshold, 0.7)
        self.assertEqual(accuracy, 1)
        with self.assertRaises(ValueError):
            choose_threshold(self.train, (0.3, 0.4, 0.5, 0.6), grid=(0.5,))
        with self.assertRaises(ValueError):
            choose_threshold(self.dev, (0.3,), grid=(0.5,))
        with self.assertRaises(ValueError):
            choose_threshold(self.dev, (0.3, 0.4), grid=(0.5, 0.5))

    def test_selective_rule_all_abstain_without_30_dev_cases(self):
        margin, selected, wrong = choose_selective_margin(self.dev, (0.1, 0.9),
                                                          cutoff=0.5)
        self.assertIsNone(margin)
        self.assertEqual((selected, wrong), (0, 0))
        out = _decisions(((1., 0.3),), (0.8,), cosine_cutoff=0.4,
                         logistic_cutoff=0.5, selective_margin=None)
        self.assertEqual(out[0], (False, True, False, True, None))

    def test_all_abstentions_preserve_original_denominator(self):
        result = _metrics(self.dev.cases, (None, None))
        self.assertEqual(result["abstained"], 2)
        self.assertEqual(result["correct"], 0)
        self.assertIsNone(result["selected_accuracy"])
        self.assertEqual(result["coverage"], 0)

    def test_binary_confusion_counts_and_original_source_records(self):
        result = _metrics(self.dev.cases, (False, True))
        self.assertEqual(result["total"], 2)
        self.assertEqual((result["tp"], result["tn"], result["fp"], result["fn"]),
                         (1, 1, 0, 0))
        self.assertEqual(result["selected_accuracy"], 1.)
        self.assertEqual(result["correct_overall"], 1.)

    def test_changed_gold_does_not_change_input_features(self):
        comp = ContextFeatureCompiler(self.train)
        original = comp.pair_features(self.train.cases[0])
        altered = replace(self.train.cases[0], gold_same=False)
        self.assertEqual(original, comp.pair_features(altered))
        self.assertEqual(self.train.cases[0].first.mention.surface, "bilade")
        self.assertEqual(self.train.cases[0].case_id, "train:1")


if __name__ == "__main__":
    unittest.main()
