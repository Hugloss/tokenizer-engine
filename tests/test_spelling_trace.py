"""Authored E1 trace fixtures. No spelling accuracy claim."""
import unittest

from tokenizer_engine.contract_io import ContractPayload, dumps, loads
from tokenizer_engine.spelling_trace import trace_lookup, trace_word
from tokenizer_engine.spelling_variants import (
    SpellingVariantIndex, VariantKey, swedish_variant_keys)


def index():
    return SpellingVariantIndex(
        ["vad", "göra", "hjälp", "Örnar"],
        reviewed_aliases=[("hjelp", "hjälp")],
        key_builder=swedish_variant_keys)


class SpellingTraceTests(unittest.TestCase):
    def test_custom_key_channels_and_edits_survive_serialization(self):
        def custom_keys(word):
            return (VariantKey("first", "shared", 10),
                    VariantKey("second+channel", "shared", 20, ("step:1 ",)))

        trace = trace_word(SpellingVariantIndex(["vad"], key_builder=custom_keys), "hvad")
        payload = ContractPayload(trace.source, (trace.decision,),
                                  transformations=trace.transformations)
        rule = loads(dumps(payload)).transformations[0].rule_id
        self.assertEqual(rule, "heuristic:first+heuristic:second%2Bchannel"
                               "+query:step%3A1%20+vocabulary:step%3A1%20")

    def test_ambiguous_lookup_keeps_truncation_evidence(self):
        idx = SpellingVariantIndex(["Vad", "vad"])
        trace = trace_lookup(idx.lookup("VAD", max_candidates=1))
        self.assertTrue(trace.decision.abstained)
        self.assertEqual(trace.decision.reason, "ambiguous_spelling")
        self.assertEqual(trace.decision.evidence[-1].kind, "truncated_candidates")
        self.assertIn("1 of 2", trace.decision.evidence[-1].detail)

    def test_trust_does_not_replace_safe_label(self):
        for word, target in (("hjelp", "hjälp"), ("VAD", "vad")):
            decision = trace_word(index(), word).decision
            self.assertEqual(decision.safe.annotations[0].label, word)
            self.assertEqual(decision.safe.rank, -1)
            self.assertEqual(decision.suggested.annotations[0].label, target)

    def test_vocabulary_side_edit_is_preserved(self):
        idx = SpellingVariantIndex(["hvad"], key_builder=swedish_variant_keys)
        trace = trace_word(idx, "vad")
        self.assertIn("vocabulary:initial_hv_to_v", trace.transformations[0].rule_id)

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
