"""Authored fixture for opt-in unknown-span partial analysis.

Synthetic mechanism controls only: no Swedish accuracy claim. Calibration of
the penalty parameters is deferred to EXP065/gold measurement.
"""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.adaptive_compounds import AdaptiveCompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer

LEXICON = {"skola": 50, "bok": 80, "hus": 60, "väg": 70}


def make(**kwargs):
    kwargs.setdefault("allow_drop_final_vowel", True)
    return CompoundTokenizer(LEXICON, **kwargs)


class UnknownSpanTest(unittest.TestCase):
    def test_default_off_unchanged(self):
        plain = make()
        explicit = make(allow_unknown_span=False)
        for word in ("skolbok", "skolflurp", "flurpbok", "flurp"):
            self.assertEqual(plain.analyze(word, top_k=4),
                             explicit.analyze(word, top_k=4))
        self.assertEqual(plain.analyze("skolflurp")[0].status, "unknown")

    def test_partial_both_positions(self):
        tokenizer = make(allow_unknown_span=True)
        top = tokenizer.analyze("skolflurp")[0]
        self.assertEqual(top.status, "partial")
        self.assertEqual([(p.surface, p.lexeme) for p in top.pieces],
                         [("skol", "skola"), ("flurp", None)])
        self.assertTrue(top.verify_round_trip())
        top = tokenizer.analyze("flurpbok")[0]
        self.assertEqual([(p.surface, p.lexeme) for p in top.pieces],
                         [("flurp", None), ("bok", "bok")])

    def test_unknown_middle_constituent(self):
        top = make(allow_unknown_span=True).analyze("husflurpbok")[0]
        self.assertEqual(top.status, "partial")
        self.assertEqual([p.lexeme for p in top.pieces],
                         ["hus", None, "bok"])

    def test_whole_word_never_partial(self):
        tokenizer = make(allow_unknown_span=True)
        self.assertEqual(tokenizer.analyze("flurp")[0].status, "unknown")
        for analysis in tokenizer.analyze("flurpbokzorp", top_k=8):
            unknowns = [p for p in analysis.pieces if p.lexeme is None]
            self.assertLessEqual(len(unknowns), 1)

    def test_known_compound_outranks_partial(self):
        top = make(allow_unknown_span=True).analyze("skolbok", top_k=4)
        self.assertEqual(top[0].status, "recognized")
        self.assertTrue(any(a.status == "partial" for a in top[1:]))

    def test_known_word_beats_high_weight_partial_at_every_width(self):
        tokenizer = CompoundTokenizer({"bok": 100000, "bokxyz": 1},
                                      allow_unknown_span=True)
        full = tokenizer.analyze("bokxyz", top_k=16)
        self.assertEqual([a.status for a in full], ["recognized", "partial", "unknown"])
        self.assertGreater(full[1].score, full[0].score)
        for width in range(1, 4):
            self.assertEqual(tokenizer.analyze("bokxyz", top_k=width), full[:width])
        self.assertEqual(tokenizer.decide("bokxyz").safe, full[0])

    def test_optimized_analyzers_share_partial_paths_and_offsets(self):
        word = "väg🙂xyzbok"
        expected = make(allow_unknown_span=True).analyze(word, top_k=8)
        self.assertEqual(expected[0].byte_boundaries, (4, 11))
        for cls in (AdaptiveCompoundTokenizer, BoundedCompoundTokenizer,
                    StreamingCompoundTokenizer):
            model = cls(LEXICON, allow_unknown_span=True, allow_drop_final_vowel=True)
            self.assertEqual(model.analyze(word, top_k=8), expected)
            if hasattr(model, "analyze_with_evidence"):
                self.assertEqual(model.analyze_with_evidence(word, top_k=8).analyses,
                                 expected)

    def test_default_preserves_exact_float_order_on_three_parts(self):
        lexicon = {"hus": 2, "arbete": 7, "plats": 1}
        reference = BoundedCompoundTokenizer(lexicon, unknown_score=-5)
        self.assertEqual(CompoundTokenizer(lexicon, unknown_score=-5).analyze("husarbetsplats"),
                         reference.analyze("husarbetsplats"))

    def test_min_length(self):
        tokenizer = make(allow_unknown_span=True, unknown_min_length=4)
        # 'xyz' is below the minimum span; no partial may use it.
        for analysis in tokenizer.analyze("bokxyz", top_k=8):
            for piece in analysis.pieces:
                if piece.lexeme is None:
                    self.assertGreaterEqual(len(piece.surface), 4)

    def test_decide_surfaces_partial(self):
        decision = make(allow_unknown_span=True).decide("skolflurp")
        self.assertEqual(decision.safe.status, "partial")
        self.assertFalse(decision.abstained)

    def test_validation(self):
        with self.assertRaises(TypeError):
            make(allow_unknown_span=1)
        with self.assertRaises(ValueError):
            make(allow_unknown_span=True, unknown_span_penalty=-1.0)
        with self.assertRaises(ValueError):
            make(allow_unknown_span=True, unknown_min_length=1)


if __name__ == "__main__":
    unittest.main()
