"""Independent checks of source-edge reuse, policy parity and bounded insertion."""

from dataclasses import FrozenInstanceError, replace
from fractions import Fraction
import math
import random
import unittest

from benchmark import ARMS, WORDS, fixture
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank
from tokenizer_engine.policy_lattice_rerank import (
    CompoundScorePolicy, rerank_compiled_lexical_lattice,
)

from benchmark import POLICIES



def configured(vocab, policy):
    return CompoundTokenizer(vocab,max_parts=policy.max_parts,
        max_word_length=128,split_penalty=policy.split_penalty,
        linker_penalty=policy.linker_penalty,edit_penalty=policy.edit_penalty,
        whole_bonus=policy.whole_bonus,unknown_score=policy.unknown_score)


class ModelParity(unittest.TestCase):
    def test_exact_576_arm_word_policy_rankings_match_frozen_compiler(self):
        comparisons = 0
        for arm in ARMS:
            vocab, words = fixture(arm)
            sources = [compile_stable_compound_rank(configured(vocab, POLICIES[0]), w)
                       for w in words]
            for policy in POLICIES:
                baseline = configured(vocab, policy)
                for src,w in zip(sources,words):
                    with self.subTest(arm=arm,word=w,penalty=policy.split_penalty):
                        fresh=compile_stable_compound_rank(baseline,w)
                        reused=rerank_compiled_lexical_lattice(src,policy)
                        self.assertEqual(reused.ranked,fresh.ranked)
                        self.assertEqual(reused.examined_updates,fresh.examined_updates)
                        self.assertEqual(reused.source_edges,fresh.source_edges)
                        self.assertEqual(reused.source_edge_count,fresh.source_edge_count)
                        self.assertEqual(reused.byte_offsets,fresh.byte_offsets)
                        self.assertTrue(all(x.analysis.verify_round_trip()
                                            for x in reused.ranked))
                        comparisons+=1
        self.assertEqual(comparisons,3*64*3)

    def test_source_scan_count_is_invariant_under_multiple_policies(self):
        class Counting(CompoundTokenizer):
            calls=0
            def _edges(self,word,pos):
                self.calls+=1
                return super()._edges(word,pos)
        tokenizer=Counting({'aaaa':5,'aaaaa':15,'aaaaaa':16},max_parts=8,max_word_length=128)
        text='a'*32
        frozen=compile_stable_compound_rank(tokenizer,text)
        self.assertEqual(tokenizer.calls,len(text))
        for p in POLICIES:
            for k in (1,3,8,16):
                reranked=rerank_compiled_lexical_lattice(frozen,p,max_k=k)
                self.assertEqual(reranked.ranked_top_k(k),reranked.ranked[:k])
                self.assertEqual(tokenizer.calls,len(text))
        self.assertEqual(frozen.ranked_top_k(16),frozen.ranked)

    def test_unknown_empty_and_unicode_surfaces_match_independent_fresh(self):
        vocab={'räk':50,'smörgås':40,'🐎🐎':80,'katt':40,'skog':50,'väg':40}
        cases=('', 'qwerty','räksmörgås','🐎🐎katt','skogsväg','a\x00b')
        for w in cases:
            src=compile_stable_compound_rank(configured(vocab,POLICIES[0]),w)
            for policy in POLICIES:
                self.assertEqual(rerank_compiled_lexical_lattice(src,policy).ranked,
                                 compile_stable_compound_rank(configured(vocab,policy),w).ranked)
                self.assertTrue(all(x.analysis.verify_round_trip()
                                    for x in rerank_compiled_lexical_lattice(src,policy).ranked))

    def test_dyadic_sum_is_from_stored_rounded_atomic_units(self):
        tokenizer=configured({'skog':40,'väg':25},POLICIES[0]);frozen=compile_stable_compound_rank(tokenizer,'skogsväg')
        for policy in POLICIES:
            result=rerank_compiled_lexical_lattice(frozen,policy)
            for item in result.ranked:
                if item.analysis.status=='recognized':
                    self.assertIsInstance(item.score_units,int)
                    frac=Fraction(item.score_units,2**1074)
                    self.assertTrue(math.isfinite(float(frac)))

    def test_tied_44_letter_example_prefix_independence(self):
        tokenizer=configured({'aaaaa':15,'aaaaaa':16},POLICIES[0])
        source=compile_stable_compound_rank(tokenizer,'a'*44)
        for policy in POLICIES:
            full=rerank_compiled_lexical_lattice(source,policy,max_k=16)
            for k in (1,2,3,8,16):
                slim=rerank_compiled_lexical_lattice(source,policy,max_k=k)
                self.assertEqual(slim.ranked,full.ranked_top_k(k))


class ResourceAndFailureControls(unittest.TestCase):
    def test_policy_default_matches_existing_splitter(self):
        tokenizer=CompoundTokenizer({'skog':10,'väg':20},max_parts=8)
        p=CompoundScorePolicy.from_splitter(tokenizer)
        self.assertEqual(p,POLICIES[0])
        with self.assertRaises(TypeError):
            CompoundScorePolicy.from_splitter(object())

    def test_policy_is_immutable_and_params_are_finite(self):
        p=POLICIES[0]
        with self.assertRaises(FrozenInstanceError):
            p.max_parts=9
        for kw in ({'max_parts':True},{'max_parts':9},{'max_parts':1},
                   {'split_penalty':-0.1},{'whole_bonus':float('nan')},
                   {'linker_penalty':float('inf')}, {'unknown_score':1e400},
                   {'edit_penalty':'3'}, {'split_penalty':False}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                CompoundScorePolicy(**kw)

    def test_bounded_update_budget_and_validation(self):
        tokenizer=configured({'aa':8,'aaa':10},POLICIES[0]);source=compile_stable_compound_rank(tokenizer,'a'*15)
        with self.assertRaisesRegex(ValueError,'budget_exceeded'):
            rerank_compiled_lexical_lattice(source,POLICIES[0],max_updates=1)
        for arg in ({'max_k':0},{'max_k':17},{'max_k':True},
                    {'max_updates':0},{'max_updates':False}):
            with self.subTest(arg=arg),self.assertRaises(ValueError):
                rerank_compiled_lexical_lattice(source,POLICIES[0],**arg)
        with self.assertRaises(TypeError):
            rerank_compiled_lexical_lattice(object(),POLICIES[0])
        with self.assertRaises(TypeError):
            rerank_compiled_lexical_lattice(source,object())

    def test_forged_source_edges_rejected(self):
        tokenizer=configured({'skog':10,'väg':20},POLICIES[0]);src=compile_stable_compound_rank(tokenizer,'skogsväg')
        edges=list(src.source_edges);first=list(edges[0]);first[0]=replace(first[0],end=len(src.word)+1);edges[0]=tuple(first)
        fake=replace(src,source_edges=tuple(edges))
        with self.assertRaisesRegex(ValueError,'malformed'):
            rerank_compiled_lexical_lattice(fake,POLICIES[0])
        with self.assertRaisesRegex(ValueError,'dimensions'):
            rerank_compiled_lexical_lattice(replace(src,source_edges=()),POLICIES[0])

    def test_modifying_original_tokenizer_after_source_freeze_is_ignored(self):
        tokenizer=configured({'skog':25,'väg':20},POLICIES[0]);src=compile_stable_compound_rank(tokenizer,'skogsväg')
        before=rerank_compiled_lexical_lattice(src,POLICIES[0]);tokenizer._whole_weights['skog']=1e10
        after=rerank_compiled_lexical_lattice(src,POLICIES[0]);self.assertEqual(before,after)

    def test_unknown_policy_tuning_does_not_mutate_source(self):
        tokenizer=configured({'aa':20},POLICIES[0]);src=compile_stable_compound_rank(tokenizer,'aa')
        saved=src
        p=CompoundScorePolicy(8,2,0.8,0.5,1.5,10000.0)
        other=rerank_compiled_lexical_lattice(src,p)
        self.assertEqual(other.ranked[0].analysis.status,'unknown')
        self.assertEqual(src,saved)


if __name__=='__main__':
    unittest.main()
