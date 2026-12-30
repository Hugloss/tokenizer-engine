import unittest
from types import SimpleNamespace
from experiments.head_aware_compounds.policy import HeadAwareGuard
from experiments.compound_editorial_qualification import GuardedCompound
from tokenizer_engine.compounds import CompoundTokenizer


class HeadAwareTests(unittest.TestCase):
    def make(self, entries, *, derivation=False, inflection=False):
        lexicon = CompoundTokenizer({w: 10.0 for w in entries},
                                     split_penalty=0.1, whole_bonus=0.0)
        morph = SimpleNamespace(
            analyze_derivation=lambda word: SimpleNamespace(unknown=not derivation),
            analyze_inflection=lambda word: SimpleNamespace(
                relations=(SimpleNamespace(kind="inflection"),) if inflection else ()))
        guard = GuardedCompound(lexicon, morph, entries)
        return guard, HeadAwareGuard(guard)

    def test_exact_head_exception_preserves_surface(self):
        guard, candidate = self.make({"måne": "noun", "vänskap": "noun"})
        word = "månevänskap"
        self.assertFalse(guard.analyze(word)[0].is_compound)
        decision = candidate.analyze(word)[0]
        self.assertTrue(decision.is_compound)
        self.assertEqual(decision.boundaries, (4,))
        self.assertTrue(decision.verify_round_trip())

    def test_real_morphology_always_vetoes(self):
        for evidence in ({"derivation": True}, {"inflection": True}):
            _, candidate = self.make({"måne": "noun", "vänskap": "noun"}, **evidence)
            self.assertFalse(candidate.analyze("månevänskap")[0].is_compound)

    def test_suffix_equal_to_head_is_not_an_exception(self):
        _, candidate = self.make({"måne": "noun", "skap": "noun"})
        self.assertFalse(candidate.analyze("måneskap")[0].is_compound)

    def test_incompatible_head_pos_stays_vetoed(self):
        _, candidate = self.make({"måne": "noun", "vänskap": "verb"})
        self.assertFalse(candidate.analyze("månevänskap")[0].is_compound)

    def test_non_compound_and_top_k(self):
        _, candidate = self.make({"måne": "noun", "vänskap": "noun"})
        self.assertFalse(candidate.analyze("måne")[0].is_compound)
        with self.assertRaises(ValueError):
            candidate.analyze("månevänskap", top_k=2)
