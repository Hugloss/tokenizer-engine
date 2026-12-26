"""Representation contract v0 conformance (A6).

Authored fixtures only: these tests verify the contract types, their
invariants, and the compound adapter mapping. They make no Swedish
accuracy claim.
"""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.contract import (
    CONTRACT_VERSION, Annotation, Decision, Evidence, Hypothesis,
    Provenance, RelationAssertion, Score, SourceText, Span, Transformation,
    decision_from_compound, fingerprint_config,
)


class SourceAndSpanTests(unittest.TestCase):
    def test_source_hash_and_lengths(self):
        source = SourceText("snöväg", language="sv")
        self.assertEqual(source.codepoint_length, 6)
        self.assertEqual(source.byte_length, 8)  # ö and ä are 2 bytes each
        self.assertEqual(len(source.sha256), 64)
        with self.assertRaises(ValueError):
            SourceText("snöväg", sha256="0" * 64)
        with self.assertRaises(ValueError):
            SourceText("lone\ud800surrogate")

    def test_span_surface_derived_and_byte_checked(self):
        source = SourceText("snösväg")
        for invalid in (True, 1.0):
            with self.assertRaises(ValueError):
                source.byte_offset(invalid)
        span = Span.of(source, 0, 4)
        self.assertEqual((span.byte_start, span.byte_end), (0, 5))
        self.assertEqual(span.surface(source), "snös")
        with self.assertRaises(ValueError):
            Span(0, 4, 0, 4).validate(source)  # byte_end must be 5
        with self.assertRaises(ValueError):
            Span(0, 99, 0, 99).validate(source)
        with self.assertRaises(ValueError):
            Span(3, 2, 3, 2)


class ScoreTests(unittest.TestCase):
    def test_probability_requires_calibration_receipt(self):
        with self.assertRaises(ValueError):
            Score(0.9, "probability")
        self.assertTrue(Score(0.9, "probability", "receipt-1").is_registered)
        self.assertTrue(Score(1.5, "log_weight").is_registered)
        self.assertFalse(Score(1.5, "future_kind").is_registered)

    def test_probability_range(self):
        for kind in ("probability", "boundary_marginal"):
            for value in (-0.1, 1.1):
                with self.assertRaises(ValueError):
                    Score(value, kind, "receipt")

    def test_nonfinite_rejected(self):
        for value in (float("nan"), float("inf"), 10 ** 400):
            with self.assertRaises(ValueError):
                Score(value, "log_weight")


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        self.source = SourceText("skogsväg")
        self.span = Span.of(self.source, 0, 5)

    def test_registered_kind_attribute_schema(self):
        ok = Annotation("compound.piece", self.span, label="skog",
                        attributes=(("linker", "s"),))
        self.assertTrue(ok.is_registered)
        self.assertEqual(ok.attribute("linker"), "s")
        with self.assertRaises(ValueError):
            Annotation("compound.piece", self.span,
                       attributes=(("bogus", "x"),))

    def test_unknown_kind_preserved_and_flagged(self):
        future = Annotation("future.kind", self.span,
                            attributes=(("anything", 1),))
        self.assertFalse(future.is_registered)

    def test_attribute_keys_sorted_unique_scalars(self):
        with self.assertRaises(ValueError):
            Annotation("word", self.span,
                       attributes=(("b", 1), ("a", 2)))
        with self.assertRaises(ValueError):
            Annotation("word", self.span, attributes=(("a", [1]),))


class HypothesisDecisionTests(unittest.TestCase):
    def setUp(self):
        self.source = SourceText("skogsväg")
        self.whole = Span.of(self.source, 0, 8)

    def _piece(self, start, end, label):
        return Annotation("compound.piece", Span.of(self.source, start, end),
                          label=label)

    def test_partition_must_tile_exactly(self):
        good = Hypothesis(self.whole,
                          (self._piece(0, 5, "skog"), self._piece(5, 8, "väg")),
                          partition=True)
        good.validate(self.source)
        gap = Hypothesis(self.whole, (self._piece(0, 4, "skog"),),
                         partition=True)
        with self.assertRaises(ValueError):
            gap.validate(self.source)
        overlap = Hypothesis(
            self.whole,
            (self._piece(0, 5, "skog"), self._piece(4, 8, "väg")),
            partition=True)
        with self.assertRaises(ValueError):
            overlap.validate(self.source)
        layer = Hypothesis(
            self.whole,
            (self._piece(0, 5, "skog"), self._piece(4, 8, "väg")),
            partition=False)
        layer.validate(self.source)  # layers may overlap

    def test_empty_status_and_safe_rank_are_checked(self):
        hyp = Hypothesis(self.whole, (), False)
        with self.assertRaises(ValueError):
            Decision(self.whole, "empty", hyp, hyp, reason="no_evidence")
        with self.assertRaises(ValueError):
            Decision(self.whole, "accepted", Hypothesis(self.whole, (), False, rank=2),
                     hyp, (hyp,))

    def test_decision_status_reason_consistency(self):
        hyp = Hypothesis(self.whole, (self._piece(0, 8, "skogsväg"),),
                         partition=True)
        Decision(self.whole, "accepted", hyp, hyp, (hyp,)).validate(self.source)
        with self.assertRaises(ValueError):
            Decision(self.whole, "accepted", hyp, hyp, (hyp,),
                     reason="no_candidate")
        with self.assertRaises(ValueError):
            Decision(self.whole, "abstained", hyp, hyp, (hyp,),
                     reason="accepted")
        with self.assertRaises(ValueError):  # ranks must be 0..n-1
            Decision(self.whole, "accepted", hyp, hyp,
                     (Hypothesis(self.whole, hyp.annotations, True, rank=1),))


class RelationAndTransformationTests(unittest.TestCase):
    def test_relation_kinds_include_abbreviation_antonym(self):
        for kind in ("synonym", "broader", "abbreviation", "antonym"):
            self.assertTrue(
                RelationAssertion("bil", "fordon", kind).is_registered)
        self.assertFalse(
            RelationAssertion("bil", "fordon", "future").is_registered)

    def test_transformation_validates_span(self):
        source = SourceText("w3xthuset")
        step = Transformation(Span.of(source, 1, 2), "ä", "stylized_3",
                              reversible=False)
        step.validate(source)


class FingerprintTests(unittest.TestCase):
    def test_config_fingerprint_stable_and_sensitive(self):
        a = fingerprint_config({"allow_s": True, "split_penalty": 2.0})
        b = fingerprint_config({"split_penalty": 2.0, "allow_s": True})
        c = fingerprint_config({"allow_s": False, "split_penalty": 2.0})
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)


class CompoundAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = CompoundTokenizer({
            "klava": 1000, "trana": 1000, "klavatrana": 1,
            "snö": 1000, "väg": 1000, "telefon": 1,
            "skola": 100, "bok": 100,
        })

    def test_clash_abstains_safe_whole_suggested_compound(self):
        source, d = self.t.decide_contract("klavatrana", language="sv")
        self.assertEqual(d.status, "abstained")
        self.assertTrue(d.abstained)
        self.assertEqual(d.reason, "whole_vs_part_clash")
        self.assertEqual([a.kind for a in d.safe.annotations],
                         ["compound.whole"])
        self.assertEqual([a.label for a in d.suggested.annotations],
                         ["klava", "trana"])
        self.assertEqual(d.suggested, d.alternatives[0])
        d.validate(source)

    def test_linked_unicode_offsets_exact(self):
        source, d = self.t.decide_contract("snösväg")
        self.assertEqual(d.status, "accepted")
        pieces = d.suggested.annotations
        self.assertEqual([a.label for a in pieces], ["snö", "väg"])
        self.assertEqual(pieces[0].attribute("linker"), "s")
        self.assertEqual(pieces[0].span.surface(source), "snös")
        self.assertEqual((pieces[0].span.end, pieces[0].span.byte_end), (4, 5))
        self.assertEqual(d.suggested.score.kind, "log_weight")
        d.validate(source)

    def test_unknown_and_empty(self):
        _, d = self.t.decide_contract("xyz")
        self.assertEqual((d.status, d.reason), ("unknown", "no_candidate"))
        self.assertEqual([a.label for a in d.safe.annotations], [None])
        self.assertTrue(d.safe.annotations[0].attribute("unknown"))
        source, d = self.t.decide_contract("")
        self.assertEqual(d.status, "empty")
        self.assertEqual(d.evidence, ())
        d.validate(source)

    def test_partial_unknown_constituent(self):
        t = CompoundTokenizer({"telefon": 100, "bok": 100},
                              allow_unknown_span=True)
        source, d = t.decide_contract("telefonxyz")
        self.assertEqual(d.status, "partial")
        self.assertEqual(d.reason, "unknown_constituent")
        labels = [a.label for a in d.suggested.annotations]
        self.assertIn("telefon", labels)
        self.assertIn(None, labels)
        d.validate(source)

    def test_allomorph_edit_attribute_carried(self):
        t = CompoundTokenizer({"skola": 100, "bok": 100},
                              allow_drop_final_vowel=True)
        _, d = t.decide_contract("skolbok")
        self.assertEqual(d.status, "accepted")
        self.assertEqual([a.label for a in d.suggested.annotations],
                         ["skola", "bok"])
        self.assertEqual(d.suggested.annotations[0].attribute("edit"),
                         "drop_final_a")

    def test_provenance_fingerprint_distinguishes_config(self):
        other = CompoundTokenizer(
            {"klava": 1000, "trana": 1000, "klavatrana": 1},
            split_penalty=3.0)
        _, d1 = self.t.decide_contract("klavatrana")
        _, d2 = other.decide_contract("klavatrana")
        self.assertTrue(d1.provenance.config_fingerprint)
        self.assertNotEqual(d1.provenance.config_fingerprint,
                            d2.provenance.config_fingerprint)
        _, d3 = self.t.decide_contract("klavatrana")
        self.assertEqual(d1.provenance.config_fingerprint,
                         d3.provenance.config_fingerprint)

    def test_fingerprint_tracks_beam_and_live_penalties(self):
        tokenizer = CompoundTokenizer({"skog": 20, "väg": 20})

        def fingerprint(k):
            return tokenizer.decide_contract("skogsväg", top_k=k)[1].provenance.config_fingerprint

        initial = fingerprint(3)
        self.assertNotEqual(initial, fingerprint(1))
        tokenizer.split_penalty += 1
        self.assertNotEqual(initial, fingerprint(3))

    def test_adapter_matches_decide_ranking(self):
        for word in ("klavatrana", "snösväg", "telefon", "xyz"):
            legacy = self.t.decide(word, top_k=3)
            source, d = decision_from_compound(legacy)
            self.assertEqual(len(d.alternatives), len(legacy.alternatives))
            for hypothesis, analysis in zip(d.alternatives,
                                            legacy.alternatives):
                self.assertEqual(
                    [a.span.surface(source) for a in hypothesis.annotations],
                    [p.surface for p in analysis.pieces])
                self.assertEqual(hypothesis.score.value, analysis.score)

    def test_contract_version_present(self):
        self.assertEqual(CONTRACT_VERSION, "0.1.0")


if __name__ == "__main__":
    unittest.main()
