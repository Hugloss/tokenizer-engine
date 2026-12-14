"""Independent exact-Fraction oracle for bounded compound ranking."""

from dataclasses import FrozenInstanceError
from fractions import Fraction
from itertools import product
import math
import random
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import (
    CompiledStableCompoundRanking, DYADIC_DENOMINATOR,
    compile_stable_compound_rank, score_float_units,
)


def as_fraction(value):
    return Fraction.from_float(float(value))


def path_fingerprint(analysis):
    return tuple((p.start, p.end, p.lexeme, p.linker, p.edit) for p in analysis.pieces)


def enumerate_all(splitter, word):
    """Independent full-path exhaustive reference: no DP or new module scorer."""
    complete = []
    def visit(pos, count, value, path):
        if pos == len(word):
            if count > 0 and value >= as_fraction(splitter.unknown_score):
                complete.append((value, path))
            return
        if count == splitter.max_parts:
            return
        for end, entry in splitter._edges(word, pos):
            change = as_fraction(math.log1p(entry.frequency))
            if count:
                change -= as_fraction(splitter.split_penalty)
            elif end == len(word):
                change += as_fraction(splitter.whole_bonus)
            if entry.linker:
                change -= as_fraction(splitter.linker_penalty)
            if entry.edit:
                change -= as_fraction(splitter.edit_penalty)
            visit(end, count + 1, value + change,
                  path + ((pos, end, entry.lexeme, entry.linker, entry.edit),))
    if word:
        visit(0, 0, Fraction(0, 1), ())
    complete.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
    # Original _edges() de-duplicates structurally identical source entries.
    found = []
    seen = set()
    for value, path in complete:
        if path not in seen:
            seen.add(path)
            found.append((value, path))
    return found


class MathControls(unittest.TestCase):
    def test_exact_binary64_scaling_uses_fraction_oracle(self):
        values = [0., -0., 0.1, -0.1, 5e-324, -5e-324,
                  0.5, 0.8, 1.0, math.pi, 1e-300, -1e-300, 1e308, -1e308]
        for number in values:
            with self.subTest(number=number):
                expected = Fraction.from_float(number) * DYADIC_DENOMINATOR
                self.assertEqual(expected.denominator, 1)
                self.assertEqual(score_float_units(number), expected.numerator)

    def test_reject_invalid_rounded_scoring_values(self):
        for x in (True, False, None, '0.5', math.inf, -math.inf, math.nan, 10**400):
            with self.subTest(value=repr(x)), self.assertRaises(ValueError):
                score_float_units(x)

    def test_binary64_addition_associative_in_exact_integer_units(self):
        values = [0.1, 0.2, 0.3, -0.6, 1e-300, -1e-300]
        actual = sum(score_float_units(x) for x in values)
        reverse = sum(score_float_units(x) for x in reversed(values))
        reference = sum((Fraction.from_float(x) for x in values), Fraction(0))*DYADIC_DENOMINATOR
        self.assertEqual(actual, reverse)
        self.assertEqual(actual, reference.numerator)
        self.assertEqual(reference.denominator, 1)


class RankingControls(unittest.TestCase):
    def test_previous_44_letter_width_counterexample_remains_visible(self):
        model=CompoundTokenizer({'aaaaa':15,'aaaaaa':16},max_parts=8,max_word_length=128)
        word='a'*44
        old_first=model.analyze(word,top_k=1)[0].boundaries
        old_full=model.analyze(word,top_k=16)[0].boundaries
        self.assertNotEqual(old_first,old_full)
        rank=compile_stable_compound_rank(model,word)
        self.assertGreater(rank.source_edge_count,0)
        self.assertGreater(rank.examined_updates,0)
        full=rank.ranked_top_k(16)
        for k in range(1,17):
            with self.subTest(k=k):
                self.assertEqual(rank.ranked_top_k(k),full[:k])
                self.assertEqual(rank.analysis_top_k(k),tuple(x.analysis for x in full[:k]))
        self.assertTrue(all(x.analysis.verify_round_trip() for x in full))

    def test_independent_exhaustive_oracle_on_128_fictional_words(self):
        model=CompoundTokenizer({'aa':7,'aaa':8,'aab':13,'aba':4,'abb':5,
                                 'ba':6,'baa':2,'bab':9,'bba':5,'bb':3},
                                max_parts=4,allow_e=True,allow_s=True,
                                max_word_length=20,unknown_score=-100.)
        rng=random.Random(18018)
        words=set()
        while len(words)<128:
            words.add(''.join(rng.choices('ab',k=rng.randint(4,12))))
        for word in sorted(words):
            with self.subTest(word=word):
                expected=enumerate_all(model,word)[:16]
                rank=compile_stable_compound_rank(model,word)
                actual=[x for x in rank.ranked if x.analysis.status=='recognized']
                self.assertEqual(len(actual),len(expected))
                for candidate,(expected_score,expected_path) in zip(actual,expected):
                    self.assertEqual(path_fingerprint(candidate.analysis),expected_path)
                    frac=expected_score*DYADIC_DENOMINATOR
                    self.assertEqual(frac.denominator,1)
                    self.assertEqual(candidate.score_units,frac.numerator)
                    self.assertTrue(candidate.analysis.verify_round_trip())

    def test_recompiling_for_each_width_preserves_exact_same_prefix(self):
        model=CompoundTokenizer({'aaaaa':15,'aaaaaa':16},max_parts=8,max_word_length=128)
        word='a'*44
        full=compile_stable_compound_rank(model,word,max_k=16)
        for k in range(1,17):
            with self.subTest(k=k):
                reduced=compile_stable_compound_rank(model,word,max_k=k)
                self.assertEqual(reduced.ranked_top_k(k),full.ranked_top_k(k))

    def test_reusing_one_rank_does_not_repeat_lexical_scans(self):
        class Count(CompoundTokenizer):
            calls=0
            def _edges(self,word,pos):
                self.calls+=1
                return super()._edges(word,pos)
        model=Count({'aa':10,'aaa':15},max_parts=8)
        compiled=compile_stable_compound_rank(model,'aaaaaaa')
        self.assertEqual(model.calls,7)
        for k in range(1,17):
            compiled.analysis_top_k(k)
        self.assertEqual(model.calls,7)

    def test_reject_forged_source_backwards_and_nonmatching_edges(self):
        class Forged(CompoundTokenizer):
            def _edges(self,word,pos):
                if pos==0:
                    old=super()._edges(word,pos)
                    return [(pos,old[0][1])]
                return super()._edges(word,pos)
        with self.assertRaisesRegex(ValueError,'source lexical candidate'):
            compile_stable_compound_rank(Forged({'aa':10}),'aaaa')

    def test_multiple_source_entries_for_one_surface_preserved(self):
        model=CompoundTokenizer({'jobb':15,'jobbe':16},allow_e=True,max_parts=4)
        rank=compile_stable_compound_rank(model,'jobbe')
        self.assertEqual({e.lexeme for e in rank.source_edges[0]}, {'jobb','jobbe'})
        self.assertTrue(rank.analysis_top_k(1)[0].verify_round_trip())

    def test_s_linker_preserves_literal_surface_and_original_lexeme(self):
        model=CompoundTokenizer({'skog':25,'väg':20},max_parts=3)
        rank=compile_stable_compound_rank(model,'skogsväg')
        r=next(x for x in rank.ranked if x.analysis.is_compound)
        self.assertEqual([x.surface for x in r.analysis.pieces],['skogs','väg'])
        self.assertEqual([x.lexeme for x in r.analysis.pieces],['skog','väg'])
        self.assertEqual(r.analysis.byte_boundaries,(5,))
        self.assertTrue(r.analysis.verify_round_trip())

    def test_elided_final_e_linker_is_explicit(self):
        model=CompoundTokenizer({'arbete':25,'plats':20},max_parts=3)
        rank=compile_stable_compound_rank(model,'arbetsplats')
        r=next(x for x in rank.ranked if x.analysis.is_compound)
        self.assertEqual(r.analysis.pieces[0].surface,'arbets')
        self.assertEqual(r.analysis.pieces[0].lexeme,'arbete')
        self.assertEqual(r.analysis.pieces[0].edit,'drop_final_e_add_s')
        self.assertTrue(r.analysis.verify_round_trip())

    def test_unicode_nul_emoji_reconstruction_and_bytes(self):
        cases=[('räksmörgås',{'räk':40,'smörgås':40}),
               ('🐎🐎katt',{'🐎🐎':40,'katt':40}),
               ('a\x00katt',{'a\x00':40,'katt':40}),
               ('åäöhus',{'åäö':40,'hus':40})]
        for word,lexicon in cases:
            with self.subTest(word=repr(word)):
                rank=compile_stable_compound_rank(CompoundTokenizer(lexicon),word)
                self.assertEqual(rank.byte_offsets[-1],len(word.encode('utf-8')))
                self.assertTrue(all(x.analysis.verify_round_trip() for x in rank.ranked))
                self.assertEqual(rank.analysis_top_k(1)[0].word,word)

    def test_unknown_fallback_and_empty_word_are_stable(self):
        model=CompoundTokenizer({'skog':20,'väg':20})
        for word in ('', 'qwerty'):
            rank=compile_stable_compound_rank(model,word)
            self.assertEqual(rank.analysis_top_k(1)[0].status,
                             'empty' if not word else 'unknown')
            for k in range(1,17):
                self.assertEqual(rank.analysis_top_k(k),rank.analysis_top_k(1))

    def test_input_admission_and_budgets_fail_without_truncating(self):
        model=CompoundTokenizer({'aa':10,'aaa':5},max_parts=8)
        for kwargs in ({'max_edges':0},{'max_edges':True},
                       {'max_updates':False},{'max_updates':0},
                       {'max_k':0},{'max_k':17}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                compile_stable_compound_rank(model,'aaaaaaa',**kwargs)
        with self.assertRaisesRegex(ValueError,'budget_exceeded'):
            compile_stable_compound_rank(model,'aaaaaaa',max_edges=1)
        with self.assertRaisesRegex(ValueError,'budget_exceeded'):
            compile_stable_compound_rank(model,'aaaaaaa',max_updates=1)
        with self.assertRaises(ValueError):
            compile_stable_compound_rank(model,'aa\ud800')
        with self.assertRaises(TypeError):
            compile_stable_compound_rank(model, b'aa')
        with self.assertRaises(TypeError):
            compile_stable_compound_rank(object(),'aa')

    def test_prepared_output_is_immutable_and_requires_valid_k(self):
        model=CompoundTokenizer({'aa':10,'aaa':15})
        rank=compile_stable_compound_rank(model,'aaaaaa')
        with self.assertRaises(FrozenInstanceError):
            rank.word='forged'
        with self.assertRaises(FrozenInstanceError):
            rank.ranked[0].score_units=1
        for bad in (0,-1,True,17,'2'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rank.ranked_top_k(bad)

    def test_no_hidden_global_cache_result_stays_frozen(self):
        model=CompoundTokenizer({'aa':10,'aaa':20})
        first=compile_stable_compound_rank(model,'aaaaaa')
        saved=first.ranked_top_k(16)
        model._whole_weights['aa']=9999.0  # hypothetical changed caller metadata only
        self.assertEqual(saved,first.ranked_top_k(16))
        second=compile_stable_compound_rank(model,'aaaaaa')
        self.assertEqual(second.ranked_top_k(16),saved)


if __name__ == '__main__':
    unittest.main()
