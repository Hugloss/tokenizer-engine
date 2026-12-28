"""Authored-fixture controls for sense_id_eval (issue #162).

Exploratory only: the fixtures are hand-authored, the predictor is
a context-keyword rule, and no held-out accuracy is claimed. The
protocol (docs/SENSE_ID_EVALUATION_PROTOCOL.md) gates any real
cohort run.
"""
import unittest

from tokenizer_engine.sense_id_eval import (
    SenseIdCase, SenseIdPrediction, evaluate_sense_ids,
    same_different_agreement)


def context_predictor(occurrence, text, surface):
    context = occurrence.context(text).lower()
    if "sitt" in context:
        return SenseIdPrediction("bench", 0.9)
    if "pengar" in context:
        return SenseIdPrediction("bank", 0.8)
    return SenseIdPrediction(None)  # abstain on unknown context


class SenseIdEvalTests(unittest.TestCase):
    def setUp(self):
        self.cases = [
            SenseIdCase("Vi sitter på banken och tittar.",
                        "banken", ("bench",)),
            SenseIdCase("Hon tog ut pengar på banken idag.",
                        "banken", ("bank",)),
            SenseIdCase("Banken stängde, men banken var full av folk.",
                        "banken", ("bank", "bench")),
        ]

    def test_per_occurrence_accuracy_counts_abstention_as_wrong(self):
        report = evaluate_sense_ids(self.cases, context_predictor)
        # Occurrence 1: "sitt" -> bench (correct). Occurrence 2:
        # "pengar" -> bank (correct). Case 3, occurrence 1: no cue
        # -> abstain (wrong for primary). Occurrence 2: "full" no
        # cue -> abstain (wrong). 2/4 correct.
        self.assertEqual(report.total, 4)
        self.assertEqual(report.accuracy, 0.5)
        self.assertEqual(report.coverage, 0.5)
        self.assertEqual(report.covered_accuracy, 1.0)
        lo, hi = report.accuracy_interval
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)

    def test_occurrences_in_one_text_are_scored_independently(self):
        report = evaluate_sense_ids(self.cases, context_predictor)
        case3 = [o for o in report.outcomes if o.case_index == 2]
        self.assertEqual(len(case3), 2)
        self.assertEqual([o.gold for o in case3], ["bank", "bench"])
        self.assertTrue(all(o.abstained for o in case3))

    def test_callback_cannot_see_other_sentences(self):
        text = "Bänken står här. Flytta bänken och bänken."
        case = SenseIdCase(text, "bänken", ("seat",) * 3)
        seen = []

        def predict(mention, sentence, surface):
            seen.append((mention.index, sentence))
            self.assertEqual(mention.context(sentence), sentence)
            self.assertEqual(sentence[mention.start:mention.end], mention.surface)
            self.assertEqual(mention.surface.casefold(), surface)
            return SenseIdPrediction("seat", 0.8)

        report = evaluate_sense_ids([case], predict, inventory={"bänken": ("seat",)})
        self.assertEqual([idx for idx, _ in seen], [0, 0, 1])
        self.assertNotIn("Flytta", seen[0][1])
        self.assertNotIn("står", seen[1][1])
        for i, out in enumerate(report.outcomes):
            self.assertEqual(out.occurrence.index, i)
            self.assertEqual(text[out.occurrence.start:out.occurrence.end], out.occurrence.surface)

    def test_curve_present_when_all_answered_rows_scored(self):
        report = evaluate_sense_ids(self.cases, context_predictor)
        self.assertIsNotNone(report.curve)
        self.assertEqual(report.curve[-1].covered, 2)
        self.assertEqual(report.curve[-1].total, 4)
        self.assertEqual(report.curve[-1].coverage, report.coverage)

    def test_validate_inventory_and_missing_occurrences(self):
        valid = {"banken": ("bank", "bench")}
        self.assertTrue(evaluate_sense_ids(
            self.cases, context_predictor, inventory=valid).inventory_checked)
        with self.assertRaisesRegex(ValueError, "prediction outside"):
            evaluate_sense_ids(self.cases, lambda *_: SenseIdPrediction("other"), inventory=valid)
        with self.assertRaisesRegex(ValueError, "gold outside"):
            evaluate_sense_ids(self.cases, context_predictor, inventory={})
        with self.assertRaises(ValueError):
            SenseIdCase("word", "missing", ())

    def test_curve_absent_when_an_answer_is_unscored(self):
        def predictor(occurrence, text, surface):
            return SenseIdPrediction("bench")  # no score
        report = evaluate_sense_ids(self.cases[:1], predictor)
        self.assertIsNone(report.curve)
        self.assertEqual(report.accuracy, 1.0)

    def test_confusion_and_per_sense(self):
        def wrong_predictor(occurrence, text, surface):
            return SenseIdPrediction("bank", 0.5)
        report = evaluate_sense_ids(self.cases, wrong_predictor)
        self.assertEqual(report.top_pair_confusion["banken"]["bench", "bank"], 2)
        self.assertEqual(report.confusion, {("bench", "bank"): 2})
        self.assertEqual(report.per_sense_accuracy["bank"], 1.0)
        self.assertEqual(report.per_sense_accuracy["bench"], 0.0)

    def test_misaligned_gold_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "gold has 2 sense IDs"):
            evaluate_sense_ids(
                [SenseIdCase("Banken stängde.", "banken",
                             ("bank", "bench"))],
                context_predictor)

    def test_empty_cohort_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty cohort"):
            evaluate_sense_ids([], context_predictor)

    def test_same_different_agreement_derived_from_sense_ids(self):
        pairs = [
            (("bank", "bank"), ("bank", "bank")),      # same, correct
            (("bank", "bank"), ("bench", "bench")),    # different, correct
            (("bank", "bank"), ("bench", "bank")),     # different, wrong
            (("bank", None), ("bench", "bench")),      # abstention: unscored
        ]
        report = same_different_agreement(pairs)
        self.assertEqual(report.total_pairs, 4)
        self.assertEqual(report.scored_pairs, 3)
        self.assertEqual(report.accuracy, 2 / 3)
        self.assertEqual(report.same_gold, 1)
        self.assertEqual(report.same_predicted, 2)
        with self.assertRaisesRegex(ValueError, "empty pair cohort"):
            same_different_agreement([])

    def test_non_prediction_return_rejected(self):
        with self.assertRaises(TypeError):
            evaluate_sense_ids(self.cases[:1], lambda *args: "bank")


if __name__ == "__main__":
    unittest.main()
