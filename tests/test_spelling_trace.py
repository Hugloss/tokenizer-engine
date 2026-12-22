"""Authored E1 trace fixtures. No spelling accuracy claim."""
import unittest

from tokenizer_engine.spelling_trace import trace_word
from tokenizer_engine.spelling_variants import (
    SpellingVariantIndex, swedish_variant_keys)


def index():
    return SpellingVariantIndex(
        ["vad", "göra", "hjälp", "Örnar"],
        reviewed_aliases=[("hjelp", "hjälp")],
        key_builder=swedish_variant_keys)


class SpellingTraceTests(unittest.TestCase):
    def test_exact_form_accepted_and_round_trips(self):
        trace = trace_word(index(), "vad")
        self.assertEqual(trace.decision.status, "accepted")
        self.assertEqual(trace.round_trip(), "vad")

    def test_heuristic_only_abstains_original_is_safe(self):
        trace = trace_word(index(), "hvad")
        self.assertEqual(trace.decision.status, "abstained")
        self.assertEqual(trace.decision.reason, "heuristic_only")
        self.assertEqual(trace.decision.safe.annotations[0].label, "hvad")
        self.assertEqual(trace.round_trip(), "hvad")
        self.assertTrue(trace.transformations)
        self.assertTrue(all(t.reversible for t in trace.transformations))
        self.assertTrue(any("initial_hv_to_v" in t.rule_id
                            for t in trace.transformations))

    def test_reviewed_alias_trusted_but_original_preserved(self):
        trace = trace_word(index(), "hjelp")
        self.assertEqual(trace.decision.status, "accepted")
        self.assertEqual(trace.decision.suggested.annotations[0].label,
                         "hjälp")
        self.assertEqual(trace.round_trip(), "hjelp")
        self.assertEqual(trace.source.text, "hjelp")

    def test_unknown_word(self):
        trace = trace_word(index(), "xyzzy")
        self.assertEqual(trace.decision.status, "unknown")
        self.assertEqual(trace.round_trip(), "xyzzy")
        self.assertEqual(trace.transformations, ())

    def test_scores_are_heuristic_strength_not_probability(self):
        trace = trace_word(index(), "hvad")
        for hypothesis in trace.decision.alternatives:
            self.assertEqual(hypothesis.score.kind, "heuristic_strength")


if __name__ == "__main__":
    unittest.main()
