"""WSD006 authored train-only, dev-only, arithmetic and source-gate tests."""
import hashlib
import math
import unittest

from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from experiments.swewic_evaluation.source_preflight import (
    Focus, ReadSplit, WiCPair,
)
from experiments.swewic_context_baselines.model import (
    PairObservations, THRESHOLDS,
    prepare_pair_observations, fit_train_and_select_dev, predict_pair,
    three_baseline_predictions, evaluate_cohort,
)
from experiments.swewic_context_baselines.evaluate import source_splits_once


def focus(text, surface="bilade"):
    doc = ContextDocument.from_text(text)
    pos = text.index(surface)
    mention = TextSpan(pos, pos+len(surface), surface)
    return Focus(doc, mention, doc.byte_offsets[pos],
                 doc.byte_offsets[pos+len(surface)], True)


def split(name, size):
    all_cases = []
    for i in range(size):
        positive = i % 2 == 0
        left = focus(f"Jag bilade till Europa med vänner {i}.")
        right = focus((f"Du bilade till Europa med vänner {i}."
                       if positive else
                       f"Du bilade upp golvet i huset {i}."))
        all_cases.append(WiCPair(f"{name}:{i}", left, right, positive))
    return ReadSplit(name, hashlib.sha256(name.encode()).hexdigest(),
                     tuple(all_cases), size//2, size//2, 0)


class FixedPairModelTests(unittest.TestCase):
    def setUp(self):
        self.train = prepare_pair_observations(split("train", 40))
        self.dev = prepare_pair_observations(split("dev", 20))

    def test_exact_feature_count_and_source_ids(self):
        self.assertEqual(self.train.split, "train")
        self.assertEqual(len(self.train.features), 40)
        self.assertEqual(len(self.train.feature_sha256), 64)
        self.assertTrue(all(len(row)==9 and
                            all(0<=x<=1 for x in row)
                            for row in self.train.features))

    def test_deterministic_train_only_fit_and_dev_only_threshold(self):
        a = fit_train_and_select_dev(self.train, self.dev)
        b = fit_train_and_select_dev(self.train, self.dev)
        self.assertEqual(a, b)
        self.assertIn(a.dev_threshold, THRESHOLDS)
        self.assertEqual(a.train_sha256, self.train.feature_sha256)
        self.assertEqual(a.dev_sha256, self.dev.feature_sha256)
        self.assertEqual(len(a.weights), 9)
        self.assertEqual(len(a.model_sha256), 64)
        self.assertTrue(all(math.isfinite(x) for x in a.weights))
        self.assertGreaterEqual(a.dev_selected_correct, 0)

    def test_wrong_split_refused_before_any_fit(self):
        with self.assertRaisesRegex(ValueError, "train-only"):
            fit_train_and_select_dev(self.dev, self.train)
        fake_test = PairObservations("test", self.dev.case_ids,
                                     self.dev.labels, self.dev.features)
        with self.assertRaisesRegex(ValueError, "train-only"):
            fit_train_and_select_dev(self.train, fake_test)

    def test_predictions_have_fixed_complete_denominators(self):
        model = fit_train_and_select_dev(self.train, self.dev)
        guesses = three_baseline_predictions(model, self.dev)
        self.assertEqual(set(guesses),
                         {"B0_always_same","B1_fixed_jaccard","B2_train_logistic"})
        outcome = evaluate_cohort(self.dev, guesses, self.dev.case_ids)
        for group in outcome.values():
            self.assertEqual((group["total"],group["selected"],group["abstained"]),
                             (20, 20, 0))
            self.assertEqual(group["correct"]+group["errors"], 20)
        self.assertEqual(outcome["B0_always_same"]["correct"], 10)
        self.assertEqual(outcome["B0_always_same"]["accuracy"], 0.5)

    def test_dev_tie_policy_rejects_malformed_or_duplicated_input(self):
        for bad in (
            PairObservations("train", (), (), ()),
            PairObservations("train", ("x",), (True,), ((0.0,)*9,)),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fit_train_and_select_dev(bad, self.dev)
        with self.assertRaises(ValueError):
            PairObservations("train", ("same","same"), (True,False),
                             ((0.0,)*9,(0.0,)*9))
        with self.assertRaises(ValueError):
            PairObservations("train", ("x",), (True,), ((float('nan'),)*9,))
        with self.assertRaises(ValueError):
            evaluate_cohort(self.dev, three_baseline_predictions(
                fit_train_and_select_dev(self.train, self.dev), self.dev),
                ("dev:0", "dev:0"))

    def test_model_remains_fixed_if_test_labels_change(self):
        model = fit_train_and_select_dev(self.train, self.dev)
        trained_digest = model.model_sha256
        row = self.dev.features[0]
        self.assertIsInstance(predict_pair(model, row), bool)
        unseen = PairObservations("test", ("test:1",),
                                  (not self.dev.labels[0],),
                                  (row,))
        _ = evaluate_cohort(unseen, three_baseline_predictions(model, unseen),
                            unseen.case_ids)
        self.assertEqual(trained_digest, model.model_sha256)

    def test_negative_original_source_sha_gate(self):
        for source in (b"", b"bad", b"PK" + b"x"*2048):
            with self.assertRaises(ValueError):
                source_splits_once(source)


if __name__ == "__main__":
    unittest.main()
