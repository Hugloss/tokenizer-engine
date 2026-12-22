"""Fixture: decide() abstention must not depend on constituent weights.

A competing segmentation filtered by unknown_score previously hid the
whole-word-vs-compound clash. structural_abstention (opt-in, default off)
checks lattice existence independent of score.
"""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer

# Compound path skol|bok scores below unknown_score=0 (unit weights),
# whole word is known: the filtering hole.
LEXICON = {"skola": 1, "bok": 1, "skolbok": 10, "hus": 50}


def make(**kwargs):
    kwargs.setdefault("allow_drop_final_vowel", True)
    return CompoundTokenizer(LEXICON, **kwargs)


class StructuralAbstentionTest(unittest.TestCase):
    def test_default_misses_filtered_clash(self):
        decision = make().decide("skolbok")
        self.assertFalse(decision.abstained)
        self.assertIsNone(decision.competing_compound)

    def test_structural_catches_filtered_clash(self):
        decision = make(structural_abstention=True).decide("skolbok")
        self.assertTrue(decision.abstained)
        self.assertEqual(decision.reason, "whole_word_vs_compound")
        self.assertEqual(
            [(p.surface, p.lexeme)
             for p in decision.competing_compound.pieces],
            [("skol", "skola"), ("bok", "bok")])
        self.assertEqual(decision.safe.pieces[0].surface, "skolbok")

    def test_no_whole_word_no_abstention(self):
        decision = make(structural_abstention=True).decide("skolhus")
        self.assertFalse(decision.abstained)

    def test_unsegmentable_whole_word_no_abstention(self):
        decision = make(structural_abstention=True).decide("hus")
        self.assertFalse(decision.abstained)

    def test_analyze_unchanged_by_flag(self):
        plain = make()
        structural = make(structural_abstention=True)
        for word in ("skolbok", "skolhus", "hus", "flurp"):
            self.assertEqual(plain.analyze(word, top_k=8),
                             structural.analyze(word, top_k=8))

    def test_validation(self):
        with self.assertRaises(TypeError):
            make(structural_abstention=1)


if __name__ == "__main__":
    unittest.main()
