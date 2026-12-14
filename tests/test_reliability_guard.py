"""WSD004: independent conflicting/novel provider guard and safe rendering."""

import dataclasses
import unittest

from tokenizer_engine.learned_gate import FamilyModel, GatePolicy
from tokenizer_engine.reliability_guard import (
    ReliabilityPolicy, guard_gated_route, guard_selection,
    prepare_family_evidence, route_guarded,
)
from tokenizer_engine.selection_bridge import route_learned
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate, render_approved,
)


MODEL = FamilyModel(
    ("travel", "demolition"), ("syntax", "lexicon", "semantic", "noise"),
    (6.0, 5.0, 4.0, -2.0), (0.0, 0.0), "toy-weight-v1", 0,
)
CANDIDATES = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "mejslade"))
GATE = GatePolicy(0.7)


def signal(sense, family, strength=2.2, provider=None):
    return EvidenceSignal(sense, provider or family + "-toy", family, strength)


def signals(sense="travel"):
    return (signal(sense, "syntax"), signal(sense, "lexicon", 2.0),
            signal(sense, "semantic", 2.0))


def route(phrase, values):
    doc = ContextDocument.from_text(phrase)
    mention, = doc.mentions("bilade")
    return doc, route_guarded(doc, mention, CANDIDATES, values, MODEL, GATE)


class ReliabilityGuardTests(unittest.TestCase):
    def test_strong_agreement_preserves_approved_expansion(self):
        doc, result = route("Jag bilade till Europa.", signals())
        self.assertTrue(result.audit.accepted)
        self.assertEqual(result.chosen_sense, "travel")
        self.assertEqual(result.audit.supporting, ("syntax", "lexicon", "semantic"))
        rendered = render_approved(doc, (result.routed,), (
            ExpansionTemplate("travel", "bilade", "körde bil", ("till",)),))
        self.assertEqual(rendered.derived, "Jag körde bil till Europa.")
        self.assertEqual(rendered.original, doc.text)

    def test_opposing_family_vetoes_high_confidence_prediction(self):
        values = (signal("travel", "syntax"), signal("travel", "lexicon", 2.0),
                  signal("demolition", "semantic", 2.0))
        doc, result = route("Jag bilade upp golvet.", values)
        self.assertEqual(result.baseline.learned.choice, "travel")
        self.assertGreater(result.baseline.learned.prediction.confidence, 0.95)
        self.assertEqual(result.audit.reason, "opposing_family")
        self.assertEqual(result.audit.opposing, ("semantic",))
        self.assertIsNone(result.chosen_sense)
        self.assertEqual(result.routed.decision.reason, "reliability_opposing_family")
        template = ExpansionTemplate("travel", "bilade", "körde bil")
        self.assertEqual(render_approved(doc, (result.routed,), (template,)).derived,
                         doc.text)

    def test_conflicting_votes_within_one_family_veto(self):
        values = signals() + (signal("demolition", "syntax", 2.1, "other-parser"),)
        doc, result = route("Jag bilade.", values)
        self.assertEqual(result.baseline.learned.choice, "travel")
        self.assertEqual(result.audit.reason, "family_conflict")
        self.assertEqual(result.audit.conflicting, ("syntax",))
        self.assertIsNone(result.chosen_sense)

    def test_unknown_family_vetoes_instead_of_silent_drop(self):
        values = signals() + (signal("travel", "new-provider-family", 2.5),)
        _, result = route("Jag bilade.", values)
        self.assertEqual(result.baseline.learned.choice, "travel")
        self.assertEqual(result.audit.reason, "unknown_family")
        self.assertEqual(result.audit.unknown, ("new-provider-family",))
        self.assertEqual(result.evidence.unknown_families, ("new-provider-family",))

    def test_negative_weight_family_not_claimed_as_independent_support(self):
        values = signals() + (signal("demolition", "noise", 2.8),)
        _, result = route("Jag bilade.", values)
        self.assertTrue(result.audit.accepted)
        self.assertIn("noise", result.audit.ignored)
        self.assertEqual(result.evidence.strength("noise", "demolition"), 2.8)
        self.assertEqual(result.audit.votes[-1].status, "ignored_nonpositive_weight")

    def test_few_strong_families_cannot_expand(self):
        values = (signal("travel", "syntax"), signal("travel", "lexicon", 0.1))
        doc, result = route("Jag bilade.", values)
        self.assertEqual(result.baseline.learned.choice, "travel")
        self.assertEqual(result.audit.reason, "insufficient_consensus")
        self.assertEqual(result.audit.supporting, ("syntax",))
        self.assertEqual(render_approved(doc, [result.routed],
                                        [ExpansionTemplate("travel", "bilade",
                                                           "körde bil")]).derived, doc.text)

    def test_existing_learned_abstention_remains_unchanged(self):
        _, result = route("Jag bilade.", ())
        self.assertEqual(result.audit.reason, "learned_abstention")
        self.assertIsNone(result.chosen_sense)
        self.assertEqual(result.baseline.learned.reason, "insufficient_families")
        self.assertEqual(result.audit.opposing, ())
        self.assertTrue(all(v.status == "not_evaluated" for v in result.audit.votes))

    def test_generator_read_once_and_source_snapshot_reused(self):
        observed = []
        def values():
            for s in signals():
                observed.append(s.family)
                yield s
        doc = ContextDocument.from_text("Jag bilade.")
        mention, = doc.mentions("bilade")
        result = route_guarded(doc, mention, CANDIDATES, values(), MODEL, GATE)
        self.assertEqual(observed, ["syntax", "lexicon", "semantic"])
        snapshot = result.evidence
        self.assertEqual(snapshot.signal_count, 3)
        self.assertEqual(snapshot.providers_by_family["syntax"], ("syntax-toy",))
        self.assertEqual(len(snapshot.signal_sha256), 64)
        self.assertEqual(guard_selection(result.baseline.learned, snapshot).reason,
                         "accepted")
        self.assertEqual(guard_selection(result.baseline.learned, snapshot,
                                         ReliabilityPolicy(min_supporting=4)).reason,
                         "insufficient_consensus")
        with self.assertRaises(TypeError):
            snapshot.by_family["syntax"] = (999.0, 999.0)

    def test_duplicate_providers_do_not_create_independent_votes(self):
        original = (signal("travel", "syntax", 2.1, "bpe"),
                    signal("travel", "lexicon", 2.0))
        multiplied = (signal("travel", "syntax", 1.9, "unigram"),
                      signal("travel", "syntax", 2.0, "wordpiece")) + original
        a = prepare_family_evidence(MODEL, original)
        b = prepare_family_evidence(MODEL, multiplied)
        self.assertEqual(a.by_family, b.by_family)
        self.assertEqual(b.strength("syntax", "travel"), 2.1)
        self.assertEqual(b.providers_by_family["syntax"],
                         ("bpe", "unigram", "wordpiece"))

    def test_unicode_repeated_mentions_keep_byte_exact_original(self):
        doc = ContextDocument.from_text("Åsa bilade till Europa 🐎 och bilade upp golvet.")
        first, second = doc.mentions("bilade")
        travel = route_guarded(doc, first, CANDIDATES, signals("travel"), MODEL, GATE)
        demolition = route_guarded(doc, second, CANDIDATES,
                                  signals("demolition"), MODEL, GATE)
        render = render_approved(doc, (travel.routed, demolition.routed), (
            ExpansionTemplate("travel", "bilade", "körde bil", ("till",)),
            ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
        ))
        self.assertEqual(render.derived,
                         "Åsa körde bil till Europa 🐎 och mejslade upp golvet.")
        self.assertEqual(render.original, doc.text)
        self.assertEqual(render.records[0].old_byte_start,
                         len("Åsa ".encode("utf-8")))
        self.assertEqual(render.records[1].reason, "expanded")

    def test_stale_model_or_malformed_policy_rejected(self):
        doc = ContextDocument.from_text("Jag bilade.")
        mention, = doc.mentions("bilade")
        base = route_learned(doc, mention, CANDIDATES, signals(), MODEL, GATE)
        with self.assertRaisesRegex(ValueError, "identity"):
            guard_gated_route(base, dataclasses.replace(
                MODEL, training_sha256="different"))
        with self.assertRaises(ValueError):
            prepare_family_evidence(dataclasses.replace(
                MODEL, weights=(float("nan"), 5.0, 4.0, -2.0)), signals())
        with self.assertRaises(ValueError):
            prepare_family_evidence(dataclasses.replace(
                MODEL, weights=list(MODEL.weights)), signals())
        for fields in ({"min_supporting": 0}, {"max_opposing": -1},
                       {"min_strength": True}, {"min_margin": float("inf")},
                       {"reject_unknown": 1}):
            with self.assertRaises(ValueError):
                ReliabilityPolicy(**fields)

    def test_invalid_unicode_nonfinite_and_unknown_sense_fail(self):
        for bad in (signal("travel", "syntax", True),
                    signal("travel", "syntax", float("nan")),
                    signal("travel", "syntax", -1.0),
                    signal("not-a-sense", "syntax"),
                    EvidenceSignal("travel", "bad", "syntax", 1,
                                   "bad\ud800")):
            with self.assertRaises(ValueError):
                prepare_family_evidence(MODEL, (bad,))


if __name__ == "__main__":
    unittest.main()
