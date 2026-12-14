"""WSD005: task-neutral, source-bound WiC pairing and abstention metrics."""

import dataclasses
import unittest

from tokenizer_engine.context_pair import (
    ContextualSense, PairOutcome, SenseInventory,
    compare_contextual_senses, score_pair_outcomes,
)
from tokenizer_engine.sense_fusion import SenseCandidate, TextSpan
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence,
)


CANDIDATES = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "mejslade"))


def evidence(sense):
    return (EvidenceSignal(sense, "dep", "syntax", 2.2),
            EvidenceSignal(sense, "lex", "lexicon", 1.8))


def make(text, sense):
    doc = ContextDocument.from_text(text)
    mention, = doc.mentions("bilade")
    result = route_evidence(doc, mention, CANDIDATES,
                            evidence(sense) if sense else ())
    return ContextualSense(doc, mention, result)


class PairPredictionTests(unittest.TestCase):
    def setUp(self):
        self.inventory = SenseInventory(("travel", "demolition"), "toy-v1")
        self.a = make("Jag bilade till Europa.", "travel")
        self.b = make("Vi bilade genom Tyskland.", "travel")
        self.c = make("Jag bilade upp golvet.", "demolition")

    def test_exact_identical_sense_ids_across_contexts(self):
        positive = compare_contextual_senses(self.a, self.b, self.inventory)
        negative = compare_contextual_senses(self.a, self.c, self.inventory)
        self.assertIs(positive.same, True)
        self.assertIs(negative.same, False)
        self.assertEqual((positive.reason, negative.reason), ("compared", "compared"))
        self.assertEqual(positive.inventory_sha256, self.inventory.sha256)
        self.assertNotEqual(positive.left_text_sha256, positive.right_text_sha256)

    def test_abstain_cannot_fabricate_binary_answer(self):
        missing = make("Vi bilade.", None)
        decision = compare_contextual_senses(self.a, missing, self.inventory)
        self.assertIsNone(decision.same)
        self.assertTrue(decision.abstained)
        self.assertEqual(decision.reason, "missing_contextual_sense")

    def test_stale_context_and_wrong_span_rejected(self):
        with self.assertRaisesRegex(ValueError, "mismatched"):
            ContextualSense(self.b.document, self.b.mention, self.a.routed)
        # Equivalent spans from another document are *value-equal* and
        # harmless; a truly changed span must fail strict identity validation.
        m = self.a.mention
        with self.assertRaises(ValueError):
            ContextualSense(self.a.document,
                            TextSpan(m.start + 1, m.end, m.surface),
                            self.a.routed)
        with self.assertRaises(TypeError):
            compare_contextual_senses(self.a, self.b, ("travel", "demolition"))

    def test_incompatible_inventory_and_bad_ids_rejected(self):
        tiny = SenseInventory(("other-a", "other-b"), "another-system")
        with self.assertRaisesRegex(ValueError, "shared inventory"):
            compare_contextual_senses(self.a, self.b, tiny)
        self.assertNotEqual(self.inventory.sha256,
                            SenseInventory(self.inventory.senses, "toy-v2").sha256)

    def test_read_only_inventory_validation(self):
        with self.assertRaises(dataclasses.FrozenInstanceError):
            self.inventory.version = "new"
        for senses, version in (
            (("travel",), "v1"), (("travel", "travel"), "v1"),
            (("travel", "demolition"), " "), (("travel", "\ud800"), "v1")
        ):
            with self.assertRaises(ValueError):
                SenseInventory(senses, version)


class PairScoringTests(unittest.TestCase):
    def test_coverage_separate_from_selected_accuracy(self):
        score = score_pair_outcomes((
            PairOutcome("a", True, True),
            PairOutcome("b", False, False),
            PairOutcome("c", True, False),
            PairOutcome("d", False, None),
        ))
        self.assertEqual((score.total, score.selected, score.abstained), (4, 3, 1))
        self.assertEqual((score.correct, score.errors), (2, 1))
        self.assertAlmostEqual(score.coverage, 0.75)
        self.assertAlmostEqual(score.selected_accuracy, 2/3)
        self.assertEqual(score.correct_overall, 0.5)
        self.assertEqual((score.positive_total, score.negative_total), (2, 2))
        self.assertEqual((score.positive_selected, score.negative_selected), (2, 1))
        self.assertEqual((score.positive_correct, score.negative_correct), (1, 1))
        self.assertIsNone(score.complete_accuracy)
        lower, upper = score.selected_accuracy_wilson95
        self.assertLess(lower, 2/3)
        self.assertGreater(upper, 2/3)

    def test_all_abstain_has_no_selected_accuracy(self):
        score = score_pair_outcomes((PairOutcome("a", True, None),
                                     PairOutcome("b", False, None)))
        self.assertEqual(score.coverage, 0.0)
        self.assertIsNone(score.selected_accuracy)
        self.assertIsNone(score.complete_accuracy)
        self.assertEqual(score.correct_overall, 0.0)
        self.assertIsNone(score.selected_accuracy_wilson95)

    def test_no_abstention_exposes_unconditional_accuracy(self):
        score = score_pair_outcomes((PairOutcome("a", True, True),
                                     PairOutcome("b", False, True)))
        self.assertAlmostEqual(score.complete_accuracy, 0.5)
        self.assertAlmostEqual(score.correct_overall, 0.5)

    def test_reject_duplicate_case_ids_and_bad_gold(self):
        for rows in (
            (), (PairOutcome("a", True, True), PairOutcome("a", False, None)),
            (PairOutcome("a", 1, True),),
            (PairOutcome("a", True, 1),),
            (PairOutcome("", True, None),),
            (object(),),
        ):
            with self.assertRaises(ValueError):
                score_pair_outcomes(rows)


if __name__ == "__main__":
    unittest.main()
