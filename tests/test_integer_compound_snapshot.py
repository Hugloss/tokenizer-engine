"""EXP018 post-hoc full-ranked integer score snapshot integration controls."""

from dataclasses import FrozenInstanceError
import sys
import unittest
from pathlib import Path

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_integer_ranking import StableCompoundRanker, IntegerCompoundSnapshot
from tokenizer_engine.compound_routing import route_decision


class CountingRanker(StableCompoundRanker):
    def __init__(self, splitter, **options):
        super().__init__(splitter, **options)
        self.compiles = 0
        self.rank_calls = 0

    def compile_word(self, word, **options):
        self.compiles += 1
        return super().compile_word(word, **options)

    def rank_compiled(self, lattice, **options):
        self.rank_calls += 1
        return super().rank_compiled(lattice, **options)


class IntegerSnapshotTests(unittest.TestCase):
    def test_one_compile_one_dp_for_many_consumer_depths(self):
        ranker = CountingRanker(CompoundTokenizer({'skog':20,'väg':20}))
        snapshot = ranker.prepare('skogsväg')
        self.assertIsInstance(snapshot,IntegerCompoundSnapshot)
        self.assertEqual((ranker.compiles,ranker.rank_calls),(1,1))
        for k in (1,2,3,8,16):
            decision = snapshot.decision_top_k(k)
            self.assertEqual(decision.alternatives,
                tuple(item.analysis for item in snapshot.rank_top_k(k)))
            self.assertIs(decision.safe,snapshot.full_decision.safe)
            self.assertEqual(decision.abstained,snapshot.full_decision.abstained)
            self.assertEqual(decision.suggested,snapshot.full_decision.suggested)
            self.assertTrue(all(x.verify_round_trip() for x in decision.alternatives))
            output = route_decision(decision,
                lambda s:list(s.encode('utf-8')),
                lambda ids:bytes(ids).decode('utf-8'))
            self.assertEqual(bytes(output.ids),'skogsväg'.encode('utf-8'))
        self.assertEqual((ranker.compiles,ranker.rank_calls),(1,1))
        with self.assertRaises(FrozenInstanceError):
            snapshot.lattice='forged'

    def test_compiled_lattice_reuse_does_not_rescan_lexicon(self):
        ranker=CountingRanker(CompoundTokenizer({'arbete':20,'plats':20}))
        lattice=ranker.compile_word('arbetsplats')
        snapshot=ranker.prepare_compiled(lattice)
        self.assertIs(snapshot.lattice,lattice)
        self.assertEqual((ranker.compiles,ranker.rank_calls),(1,1))
        for k in (1,3,8,16):
            self.assertEqual(snapshot.decision_top_k(k),ranker._decision_from_ranked(
                lattice,snapshot.ranked,top_k=k))
        self.assertEqual((ranker.compiles,ranker.rank_calls),(1,1))

    def test_safe_collision_preserved_all_depths(self):
        ranker=CountingRanker(CompoundTokenizer({'fo':500,'obar':500,'foobar':1}))
        prepared=ranker.prepare('foobar')
        self.assertEqual((ranker.compiles,ranker.rank_calls),(1,1))
        for k in (1,3,8,16):
            d=prepared.decision_top_k(k)
            self.assertTrue(d.abstained)
            self.assertFalse(d.safe.is_compound)
            self.assertTrue(d.competing_compound.is_compound)
            self.assertTrue(d.safe.verify_round_trip())

    def test_all_authored_forms_and_unknowns(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'/'compound_lattice'))
        try:
            from fixture import make_fixture
        finally:
            sys.path.pop(0)
        vocab,splits=make_fixture()
        ranker=CountingRanker(CompoundTokenizer(vocab))
        for rows in splits.values():
            for row in rows:
                snapshot=ranker.prepare(row.word)
                for k in (1,3,8,16):
                    self.assertEqual(snapshot.rank_top_k(k),snapshot.ranked[:k])
                    self.assertTrue(snapshot.decision_top_k(k).safe.verify_round_trip())
        self.assertEqual((ranker.compiles,ranker.rank_calls),(313,313))
        t=StableCompoundRanker(CompoundTokenizer({}))
        for word in ('', '🐎', 'å\x00🐎','नमस्ते'):
            self.assertTrue(t.prepare(word).decision_top_k(8).safe.verify_round_trip())

    def test_invalid_depths_are_rejected(self):
        snapshot=StableCompoundRanker(CompoundTokenizer({'aa':20})).prepare('aa')
        for bad in (0,-1,17,True,None,1.0):
            with self.assertRaises(ValueError):snapshot.rank_top_k(bad)
            with self.assertRaises(ValueError):snapshot.decision_top_k(bad)


if __name__=='__main__':unittest.main()
