"""Frozen EXP020 benchmark comparability and independent small-path score oracle."""

from fractions import Fraction
from itertools import product
import math
import unittest
from benchmark import ARMS, WORDS, ROUNDS, POLICIES, K_VALUES, fixture, configured, summarize
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank
from tokenizer_engine.policy_lattice_rerank import rerank_compiled_lexical_lattice


def independent_complete_paths(tokenizer, word, policy):
    """Exhaustive Fraction reference, no calls to either DP/reranker algorithm."""
    found = []
    def visit(pos, prefix, score):
        if pos == len(word):
            if prefix and score >= Fraction.from_float(policy.unknown_score):
                found.append((score, prefix))
            return
        if len(prefix) >= policy.max_parts:
            return
        for end, entry in tokenizer._edges(word, pos):
            atomic=Fraction.from_float(math.log1p(entry.frequency))
            penalty=Fraction(0)
            if prefix:
                penalty-=Fraction.from_float(policy.split_penalty)
            elif end == len(word):
                penalty+=Fraction.from_float(policy.whole_bonus)
            if entry.linker:
                penalty-=Fraction.from_float(policy.linker_penalty)
            if entry.edit:
                penalty-=Fraction.from_float(policy.edit_penalty)
            visit(end,prefix+((pos,end,entry.lexeme,entry.linker,entry.edit),),
                  score+atomic+penalty)
    if word:
        visit(0,(),Fraction(0))
    found.sort(key=lambda t:(-t[0],len(t[1]),t[1]))
    result=[]
    seen=set()
    for score,path in found:
        if path not in seen:
            seen.add(path);result.append((int(score*(2**1074)),path))
        if len(result)>=16:
            break
    return result


class FrozenBenchmarkTests(unittest.TestCase):
    def test_exact_frozen_grid_and_source_generator(self):
        self.assertEqual(ARMS,('sparse_swedish_style','medium_ab','dense_ties'))
        self.assertEqual((WORDS,ROUNDS,K_VALUES,len(POLICIES)),(64,9,(1,3,8),3))
        for arm in ARMS:
            with self.subTest(arm=arm):
                v,w=fixture(arm)
                self.assertEqual((v,w),fixture(arm))
                self.assertEqual(len(w),64)
                self.assertEqual(len(v),len(set(v)))

    def test_negative_cost_preserved_and_break_even_not_faked(self):
        pairs=[{'recompile_ns':1000+100*i,'rerank_ns':1300+100*i,
                'cached_slices_ns':40+i} for i in range(9)]
        report=summarize(pairs,500)
        self.assertTrue(report['rerank_regression'])
        self.assertIsNone(report['estimated_break_even_three_policy_batches'])
        self.assertLess(report['rerank_relative_speed'],1.)
        self.assertEqual(report['cached_slices_median_ns_per_192'],44)

    def test_positive_cost_reports_cold_build_and_number_of_policy_batches(self):
        pairs=[{'recompile_ns':4000,'rerank_ns':1500,'cached_slices_ns':30} for _ in range(9)]
        r=summarize(pairs,8000)
        self.assertEqual(r['estimated_break_even_three_policy_batches'],4)
        self.assertEqual(r['first_three_policy_batches_including_source_ns'],9500)
        self.assertEqual(r['rerank_relative_speed'],4000/1500)
        self.assertFalse(r['rerank_regression'])

    def test_independent_exhaustive_fraction_scoring_for_every_policy(self):
        vocab={'aa':7,'aaa':8,'aab':13,'aba':4,'abb':5,
               'ba':6,'baa':2,'bab':9,'bba':5,'bb':3}
        model=configured(vocab,POLICIES[0])
        words=(''.join(c) for n in range(3,8) for c in product('ab',repeat=n))
        checked=0
        for w in words:
            source=compile_stable_compound_rank(model,w)
            for policy in POLICIES:
                expectation=independent_complete_paths(configured(vocab,policy),w,policy)
                result=rerank_compiled_lexical_lattice(source,policy)
                actual=[(x.score_units,
                         tuple((p.start,p.end,p.lexeme,p.linker,p.edit)
                               for p in x.analysis.pieces))
                        for x in result.ranked if x.analysis.status=='recognized']
                self.assertEqual(actual,expectation)
                checked+=1
        self.assertEqual(checked,3*sum(2**n for n in range(3,8)))


if __name__=='__main__':
    unittest.main()
