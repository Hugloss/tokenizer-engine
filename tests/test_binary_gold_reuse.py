"""EXP029: exact source/evidence parity and no-duplicate-work controls."""
from dataclasses import FrozenInstanceError, replace
from itertools import product
import random
import unittest

from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    prepare_binary_evaluation, compare_binary_evaluations,
)
from tokenizer_engine.binary_gold_reuse import (
    CompiledBinaryGoldCohort, compile_binary_gold_cohort,
    prepare_predictions_for_cohort,
)


class OneShot:
    def __init__(self, values):
        self.values = tuple(values)
        self.calls = 0

    def __iter__(self):
        self.calls += 1
        if self.calls != 1:
            raise AssertionError("prediction stream iterated more than once")
        yield from self.values


class BinaryCohortControls(unittest.TestCase):
    def setUp(self):
        self.scope = "authored-synthetic-original-0"
        self.ids = ("first:1", "å:2", "🐎:3", "a\x00b:4")
        self.gold = (True, False, True, False)
        self.base = prepare_binary_evaluation((
            PairOutcome(name, gold, None)
            for name, gold in zip(self.ids, self.gold)), self.scope)
        self.compiled = compile_binary_gold_cohort(self.base)

    def test_explicit_immutable_source_and_public_precomputed_gold(self):
        src = self.compiled
        self.assertIsInstance(src, CompiledBinaryGoldCohort)
        self.assertEqual(src.scope, self.scope)
        self.assertEqual(src.case_ids, self.ids)
        self.assertEqual(src.gold, self.gold)
        self.assertEqual(src.sorted_case_ids, tuple(sorted(self.ids)))
        self.assertEqual(src.index_by_case_id["🐎:3"], 2)
        self.assertEqual(src.gold_sha256, self.base.gold_sha256)
        with self.assertRaises(TypeError):
            src.index_by_case_id["any"] = 10
        with self.assertRaises(FrozenInstanceError):
            src.scope = "changed"

    def test_four_models_exact_complete_reference_parity(self):
        original = self.compiled
        for predictions in product((True, False, None), repeat=4):
            candidate = prepare_predictions_for_cohort(original, predictions)
            reference = prepare_binary_evaluation(
                (PairOutcome(i, g, p) for i, g, p in
                 zip(original.case_ids, original.gold, predictions)), self.scope)
            self.assertEqual(candidate, reference)
            self.assertEqual(candidate.decision_sha256, reference.decision_sha256)
            self.assertEqual(candidate.gold_sha256, reference.gold_sha256)
            self.assertEqual(candidate.case_ids, reference.case_ids)
            self.assertEqual(dict(candidate.by_case_id), dict(reference.by_case_id))
            self.assertEqual(compare_binary_evaluations(candidate, reference),
                             compare_binary_evaluations(reference, candidate))

    def test_300_varied_exact_evidence_and_pairwise_results(self):
        rng = random.Random(29029)
        for i in range(300):
            n = rng.randrange(1, 25)
            ids = tuple(f"{i}:å:{j}" for j in range(n))
            gold = tuple(rng.choice((True, False)) for _ in ids)
            reference = prepare_binary_evaluation(
                (PairOutcome(name, g, None) for name, g in zip(ids, gold)),
                f"source:{i}",
            )
            compiled = compile_binary_gold_cohort(reference)
            pred_a = tuple(rng.choice((True, False, None)) for _ in ids)
            pred_b = tuple(rng.choice((True, False, None)) for _ in ids)
            old_a = prepare_binary_evaluation((
                PairOutcome(name, g, p) for name, g, p in zip(ids, gold, pred_a)),
                reference.scope)
            old_b = prepare_binary_evaluation((
                PairOutcome(name, g, p) for name, g, p in zip(ids, gold, pred_b)),
                reference.scope)
            new_a = prepare_predictions_for_cohort(compiled, pred_a)
            new_b = prepare_predictions_for_cohort(compiled, pred_b)
            self.assertEqual((new_a, new_b), (old_a, old_b))
            self.assertEqual(compare_binary_evaluations(new_a, new_b),
                             compare_binary_evaluations(old_a, old_b))

    def test_one_shot_stream_consumed_once_and_source_unchanged(self):
        original = self.base
        stream = OneShot((None, True, False, None))
        candidate = prepare_predictions_for_cohort(self.compiled, stream)
        self.assertEqual(stream.calls, 1)
        self.assertEqual(candidate.cases[0].predicted_same, None)
        self.assertEqual(original, self.base)
        self.assertEqual(self.compiled.index_by_case_id["å:2"], 1)
        for _ in range(8):
            self.assertEqual(
                prepare_predictions_for_cohort(self.compiled, (None, True, False, None)),
                candidate)

    def test_missing_extra_or_invalid_predictions_fail_closed(self):
        for predictions, message in (
            ((True, None, False), "missing"),
            ((True, None, False, True, False), "extra"),
            ((True, None, 1, False), "bool"),
            ((True, None, "false", False), "bool"),
            ((True, None, False, 0), "bool"),
        ):
            with self.subTest(predictions=predictions), self.assertRaisesRegex(ValueError,message):
                prepare_predictions_for_cohort(self.compiled, predictions)
        with self.assertRaisesRegex(ValueError, "missing"):
            prepare_predictions_for_cohort(self.compiled, iter(()))
        with self.assertRaises(TypeError):
            prepare_predictions_for_cohort(self.compiled, "1,0,1,0")

    def test_bad_source_or_budget_rejected_without_fabrication(self):
        with self.assertRaises(TypeError):
            compile_binary_gold_cohort(object())
        with self.assertRaises(TypeError):
            prepare_predictions_for_cohort(object(), (True, False))
        for kw in ({"max_model_predictions": 0},
                   {"max_model_predictions": True},
                   {"max_model_predictions": 3},
                   {"max_model_predictions": 1_000_001}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                prepare_predictions_for_cohort(self.compiled,
                                               (True, False, True, False), **kw)

    def test_source_reference_rejected_when_malformed(self):
        source = self.base
        bad_source = replace(source, cases=())
        with self.assertRaisesRegex(ValueError, "dimensions"):
            compile_binary_gold_cohort(bad_source)
        fake = replace(source, gold_sha256="wrong")
        # A caller-forged gold digest is not authenticated by this source-only
        # component, and the original source factory remains responsible for
        # SHA provenance. It must not be elevated to a licensing guarantee.
        compiled = compile_binary_gold_cohort(fake)
        self.assertEqual(compiled.gold_sha256, "wrong")

    def test_no_model_training_or_language_metadata_needed(self):
        stream = (True, False, None, None)
        snapshot = prepare_predictions_for_cohort(self.compiled, stream)
        self.assertTrue(all(type(x.gold_same) is bool for x in snapshot.cases))
        self.assertEqual(len(snapshot.decision_sha256), 64)


if __name__ == "__main__":
    unittest.main()
