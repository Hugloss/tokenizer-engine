"""Authored fixture for opt-in unknown-span partial analysis.

Synthetic mechanism controls only: no Swedish accuracy claim. Calibration of
the penalty parameters is deferred to EXP065/gold measurement.
"""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer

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
