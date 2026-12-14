"""WSD002: exact source-family collapse, train/validation boundaries, softmax checks."""

import dataclasses
import math
import unittest

from tokenizer_engine.learned_gate import (
    LabeledSignals, GatePolicy, equal_family_reference,
    fit_family_model, tune_validation,
)
from tokenizer_engine.sense_router import EvidenceSignal
from experiments.learned_sense_gate.fixture import SENSES, FAMILIES, cases


def rows(split):
    return tuple(LabeledSignals(c.case_id, c.split, c.gold, c.signals)
                 for c in cases(split))


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = rows("train")
        cls.validation = rows("validation")
        cls.model = fit_family_model(cls.train, SENSES)
        cls.base = equal_family_reference(SENSES, cls.model.families)

    def test_frozen_generator_counts_and_disjoint_ids(self):
        cohorts = [rows(split) for split in ("train", "validation", "test", "shift")]
        self.assertEqual(list(map(len, cohorts)), [400, 150, 150, 150])
        ids = [row.case_id for cohort in cohorts for row in cohort]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(self.train[0].signals), 7)
        self.assertEqual([x.family for x in self.train[0].signals].count("statistical"), 3)

    def test_train_fits_negative_weight_to_misleading_signal(self):
        result = dict(zip(self.model.families, self.model.weights))
        self.assertLess(result["noise"], 0)
        self.assertGreater(result["syntax"], 0)
        self.assertEqual(self.model.fitting_steps, 300)
        self.assertEqual(len(self.model.training_sha256), 64)

    def test_fitted_and_baseline_normalized_and_reproducible(self):
        example = self.train[1].signals
        for model in (self.model, self.base):
            decision = model.predict(example)
            self.assertAlmostEqual(sum(v for _, v in decision.scores), 1.0, places=13)
            self.assertTrue(all(0 <= v <= 1 for _, v in decision.scores))
            self.assertEqual(decision, model.predict(tuple(reversed(example))))
        self.assertEqual(self.model, fit_family_model(self.train, SENSES))

    def test_correlated_three_providers_count_as_one(self):
        model = self.model
        a = (EvidenceSignal("travel", "bpe", "statistical", 2),
             EvidenceSignal("travel", "unigram", "statistical", 2),
             EvidenceSignal("travel", "wordpiece", "statistical", 2))
        same = (EvidenceSignal("travel", "bpe", "statistical", 2),)
        self.assertEqual(model.predict(a), model.predict(same))
        self.assertEqual(model.predict(a).active_families, ("statistical",))
        self.assertIsNone(model.select(a, GatePolicy(0.5)).choice)

    def test_training_rejects_non_train_or_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "wrong split"):
            fit_family_model(self.validation, SENSES)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            fit_family_model(self.train + (self.train[0],), SENSES)
        with self.assertRaises(ValueError):
            fit_family_model(self.train, ("travel", "travel"))

    def test_validation_rejects_test_input(self):
        with self.assertRaisesRegex(ValueError, "wrong split"):
            tune_validation(self.model, rows("test"))
        p = tune_validation(self.model, self.validation)
        self.assertTrue(p.abstain_all or p.validation_selected >= 10)
        self.assertTrue(p.abstain_all or p.validation_unsafe / p.validation_selected <= 0.15)

    def test_non_numeric_evidence_and_unseen_family(self):
        model = self.model
        for weight in (float("nan"), float("inf"), -1, True):
            with self.assertRaises(ValueError):
                model.predict((EvidenceSignal("travel", "bad", "syntax", weight),))
        with self.assertRaises(ValueError):
            model.predict((EvidenceSignal("unknown", "bad", "syntax", 2),))
        p = model.predict((EvidenceSignal("travel", "external", "newsource", 3),))
        self.assertEqual(p.unknown_families, ("newsource",))
        self.assertEqual(p.active_families, ())
        self.assertEqual(model.select((EvidenceSignal("travel", "external", "newsource", 3),),
                                      GatePolicy(0.5)).reason, "insufficient_families")

    def test_zero_evidence_and_fail_closed_policy(self):
        model = self.model
        result = model.select((), GatePolicy(0.5))
        self.assertIsNone(result.choice)
        self.assertEqual(result.reason, "insufficient_families")
        self.assertEqual(model.select((), GatePolicy(1.1, abstain_all=True)).reason,
                         "validation_risk_budget")
        with self.assertRaises(ValueError):
            model.select((), GatePolicy(float("nan")))
        with self.assertRaises(ValueError):
            tune_validation(model, self.validation, max_unsafe_rate=-1)

    def test_weak_budget_can_produce_abstain_all(self):
        gate = tune_validation(self.model, self.validation, max_unsafe_rate=0,
                               min_selected=150)
        self.assertTrue(gate.abstain_all)
        self.assertIsNone(self.model.select(self.validation[1].signals, gate).choice)

    def test_negative_control_shuffled_training_labels(self):
        # Fixed reversal is intentionally anti-target; not a new held-out result.
        flipped = tuple(dataclasses.replace(r, gold=(None if r.gold is None else
                  SENSES[1 - SENSES.index(r.gold)])) for r in self.train)
        other = fit_family_model(flipped, SENSES)
        self.assertLess(dict(zip(other.families, other.weights))["syntax"], 0)

    def test_labeled_rows_have_exact_original_provider_counts(self):
        for item in self.train[:20]:
            self.assertEqual(len(item.signals), 7)
            self.assertEqual(len({s.family for s in item.signals}), 5)


if __name__ == "__main__":
    unittest.main()
