"""Authored minimal-pair fixture for opt-in Swedish stem allomorphs.

These cases are synthetic mechanism controls, not evidence of real Swedish
boundary accuracy. Each transition family is default-off; the fixture checks
that enabling exactly one family admits its forms, that near-miss forms stay
unrecognized, and that default analyses are unchanged.
"""

import math
import unittest

from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer

ALL_FLAGS = dict(
    allow_a=True,
    allow_drop_final_vowel=True,
    allow_replace_final_a=True,
    allow_degemination=True,
    allow_head_inflection=True,
)

# (lexicon, enabling flag, word, expected surfaces, expected lexemes,
#  expected linker/edit of the changed piece)
POSITIVE_CASES = (
    ({"barn": 50, "skara": 50}, "allow_a", "barnaskara",
     ("barna", "skara"), ("barn", "skara"), ("a", "")),
    ({"skola": 50, "bok": 50}, "allow_drop_final_vowel", "skolbok",
     ("skol", "bok"), ("skola", "bok"), ("", "drop_final_a")),
    ({"pojke": 50, "vän": 50}, "allow_drop_final_vowel", "pojkvän",
     ("pojk", "vän"), ("pojke", "vän"), ("", "drop_final_e")),
    ({"kyrka": 50, "gård": 50}, "allow_replace_final_a", "kyrkogård",
     ("kyrko", "gård"), ("kyrka", "gård"), ("", "replace_final_a_with_o")),
    ({"gata": 50, "kök": 50}, "allow_replace_final_a", "gatukök",
     ("gatu", "kök"), ("gata", "kök"), ("", "replace_final_a_with_u")),
    ({"ägg": 50, "gula": 50}, "allow_degemination", "äggula",
     ("ägg", "ula"), ("ägg", "gula"), ("", "drop_initial_duplicate_consonant")),
    ({"buss": 50, "station": 50}, "allow_degemination", "busstation",
     ("buss", "tation"), ("buss", "station"),
     ("", "drop_initial_duplicate_consonant")),
    ({"arbete": 50, "plats": 50}, "allow_head_inflection", "arbetsplatserna",
     ("arbets", "platserna"), ("arbete", "plats"),
     ("", "head_inflection_erna")),
    ({"bok": 50, "hylla": 50}, "allow_head_inflection", "bokhyllor",
     ("bok", "hyllor"), ("bok", "hylla"),
     ("", "drop_final_a_head_inflection_or")),
    ({"skol": 50, "pojke": 50}, "allow_head_inflection", "skolpojkar",
     ("skol", "pojkar"), ("skol", "pojke"),
     ("", "drop_final_e_head_inflection_ar")),
)


class AllomorphFixtureTests(unittest.TestCase):
    def test_each_family_admits_its_forms_only_when_enabled(self):
        for lexicon, flag, word, surfaces, lexemes, marker in POSITIVE_CASES:
            with self.subTest(word=word, flag=flag):
                off = CompoundTokenizer(lexicon).analyze(word)[0]
                self.assertNotEqual(
                    tuple(p.lexeme for p in off.pieces), lexemes)
                on = CompoundTokenizer(lexicon, **{flag: True}).analyze(word)[0]
                self.assertTrue(on.is_compound)
                self.assertEqual(tuple(p.surface for p in on.pieces), surfaces)
                self.assertEqual(tuple(p.lexeme for p in on.pieces), lexemes)
                self.assertIn(marker, [(p.linker, p.edit) for p in on.pieces])
                self.assertTrue(on.verify_round_trip())

    def test_near_miss_forms_stay_unrecognized(self):
        cases = (
            # Stem allomorphs are nonfinal-only.
            ({"skola": 50}, "allow_drop_final_vowel", "skol"),
            ({"bok": 50, "skola": 50}, "allow_drop_final_vowel", "bokskol"),
            ({"kyrka": 50}, "allow_replace_final_a", "kyrko"),
            # Linking -a- must not dangle.
            ({"barn": 50}, "allow_a", "barna"),
            # Degemination needs the identical double consonant in the
            # surface, and cannot start a word.
            ({"ägg": 50, "gula": 50}, "allow_degemination", "ägula"),
            ({"gula": 50}, "allow_degemination", "ula"),
            # An inflected head must end the word.
            ({"plats": 50, "hus": 50}, "allow_head_inflection",
             "platsernahus"),
        )
        for lexicon, flag, word in cases:
            with self.subTest(word=word, flag=flag):
                analysis = CompoundTokenizer(
                    lexicon, **{flag: True}).analyze(word)[0]
                self.assertEqual(analysis.status, "unknown")
                self.assertTrue(analysis.verify_round_trip())

    def test_only_swedish_consonants_can_degeminate(self):
        for char in ("1", "-", "Å", "ö", "😀"):
            with self.subTest(char=char):
                left = "ab" + char * 2
                tokenizer = CompoundTokenizer(
                    {left: 50, char + "hus": 50}, allow_degemination=True)
                self.assertEqual(tokenizer.analyze(left + "hus")[0].status,
                                 "unknown")

    def test_triple_consonant_surface_is_direct_not_degeminated(self):
        analysis = CompoundTokenizer(
            {"ägg": 50, "gula": 50}, allow_degemination=True,
        ).analyze("ägggula")[0]
        self.assertEqual(tuple(p.surface for p in analysis.pieces),
                         ("ägg", "gula"))
        self.assertTrue(all(not p.edit for p in analysis.pieces))

    def test_default_analyses_unchanged_by_new_flags(self):
        lexicon = {"barn": 50, "skara": 50, "skola": 50, "bok": 50,
                   "kyrka": 50, "gård": 50, "ägg": 50, "gula": 50,
                   "arbete": 50, "plats": 50, "skog": 50, "väg": 50}
        words = ("barnaskara", "skolbok", "kyrkogård", "äggula",
                 "arbetsplatserna", "skogsväg", "ingenting")
        default = CompoundTokenizer(lexicon)
        explicit_off = CompoundTokenizer(
            lexicon, **{flag: False for flag in ALL_FLAGS})
        for word in words:
            self.assertEqual(default.analyze(word, top_k=4),
                             explicit_off.analyze(word, top_k=4))

    def test_all_families_compose(self):
        lexicon = {"barn": 50, "skara": 50, "skola": 50, "bok": 50,
                   "kyrka": 50, "gård": 50, "ägg": 50, "gula": 50,
                   "arbete": 50, "plats": 50}
        tokenizer = CompoundTokenizer(lexicon, **ALL_FLAGS)
        for word in ("barnaskara", "skolbok", "kyrkogård", "äggula",
                     "arbetsplatserna"):
            analysis = tokenizer.analyze(word)[0]
            self.assertTrue(analysis.is_compound, word)
            self.assertTrue(analysis.verify_round_trip(), word)

    def test_inflected_compound_still_abstains_against_whole_word(self):
        tokenizer = CompoundTokenizer(
            {"arbete": 1000, "plats": 1000, "arbetsplatserna": 1},
            allow_head_inflection=True)
        decision = tokenizer.decide("arbetsplatserna")
        self.assertTrue(decision.abstained)
        self.assertTrue(decision.suggested.is_compound)
        self.assertFalse(decision.safe.is_compound)

    def test_non_boolean_flags_rejected(self):
        for flag in ALL_FLAGS:
            with self.subTest(flag=flag):
                with self.assertRaises(TypeError):
                    CompoundTokenizer({"bok": 50}, **{flag: 1})

    def test_exact_topk_vs_exhaustive_enumeration_all_flags(self):
        lexicon = {"skola": 12, "bok": 11, "ägg": 13, "gula": 9,
                   "plats": 10, "arbete": 14}
        tokenizer = CompoundTokenizer(lexicon, max_parts=4, **ALL_FLAGS)
        for word in ("skolbok", "äggula", "arbetsplatserna", "bokplatser"):
            choices = []

            def visit(pos, score, path):
                if pos == len(word):
                    choices.append((score, path))
                    return
                if len(path) == 4:
                    return
                for end, entry in tokenizer._edges(word, pos):
                    gain = math.log1p(entry.frequency)
                    if path:
                        gain -= tokenizer.split_penalty
                    elif end == len(word):
                        gain += tokenizer.whole_bonus
                    gain -= tokenizer.linker_penalty if entry.linker else 0
                    gain -= tokenizer.edit_penalty if entry.edit else 0
                    visit(end, score + gain,
                          path + ((pos, end, entry.lexeme,
                                   entry.linker, entry.edit),))

            visit(0, 0.0, ())
            choices = [(s, path) for s, path in choices
                       if s >= tokenizer.unknown_score]
            choices.sort(key=lambda v: (-v[0], len(v[1]), v[1]))
            choices.append((tokenizer.unknown_score, ()))
            choices.sort(key=lambda v: (-v[0], len(v[1]), v[1]))
            got = tokenizer.analyze(word, top_k=8)
            self.assertEqual(len(got), min(8, len(choices)), word)
            for answer, (score, route) in zip(got, choices):
                self.assertAlmostEqual(answer.score, score)
                self.assertEqual(
                    tuple((p.start, p.end, p.lexeme, p.linker, p.edit)
                          for p in answer.pieces
                          if answer.status == "recognized"), route)

    def test_dp_variants_and_stable_rank_agree(self):
        # Constraints are enforced in _edges, so the bounded, streaming and
        # compiled-ranking paths must not resurrect inadmissible pieces.
        lexicon = {"ägg": 50, "gula": 50, "arbete": 50, "plats": 50,
                   "skola": 50, "bok": 50}
        base = CompoundTokenizer(lexicon, **ALL_FLAGS)
        bounded = BoundedCompoundTokenizer(lexicon, **ALL_FLAGS)
        streaming = StreamingCompoundTokenizer(lexicon, **ALL_FLAGS)
        for word in ("äggula", "arbetsplatserna", "skolbok", "ägula"):
            expected = base.analyze(word, top_k=4)
            self.assertEqual(bounded.analyze(word, top_k=4), expected)
            self.assertEqual(streaming.analyze(word, top_k=4), expected)
            ranked = compile_stable_compound_rank(base, word, max_k=4)
            self.assertEqual(
                tuple(tuple(p.lexeme for p in a.pieces)
                      for a in ranked.analysis_top_k(4)),
                tuple(tuple(p.lexeme for p in a.pieces) for a in expected))


if __name__ == "__main__":
    unittest.main()
