"""EXP044: exact strict score-floor admission under previously ordered beams.

Full public result parity remains more important than saving path objects.
All fixtures are authored and independent of real Swedish annotation.
"""
from dataclasses import replace
import random
import unittest
from unittest.mock import patch

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine import stable_compound_rank as module


def compile_rank(model, word, *, strategy="ordered", reuse=False, k=16, **budgets):
    return module.compile_stable_compound_rank(
        model, word, max_k=k, reuse_atomic_scores=reuse,
        beam_strategy=strategy, **budgets,
    )


class ScoreFloorTests(unittest.TestCase):
    def assert_full_parity(self, model, word, *, max_k=16):
        for reuse in (False, True):
            with self.subTest(word=repr(word), reuse=reuse):
                original = compile_rank(model, word, strategy="reference",
                                        reuse=reuse, k=max_k)
                ordered = compile_rank(model, word, reuse=reuse, k=max_k)
                floor = compile_rank(model, word, strategy="ordered_score_floor",
                                     reuse=reuse, k=max_k)
                self.assertEqual(floor, ordered)
                self.assertEqual(floor, original)
                self.assertEqual(floor.examined_updates, ordered.examined_updates)
                self.assertEqual(floor.atomic_score_evaluations,
                                 ordered.atomic_score_evaluations)
                self.assertEqual(floor.source_edges, ordered.source_edges)
                self.assertTrue(all(x.analysis.verify_round_trip()
                                    for x in floor.ranked))
                for k in range(1, max_k + 1):
                    self.assertEqual(floor.ranked_top_k(k),
                                     ordered.ranked_top_k(k))
        return floor

    def test_strict_cutoff_preserves_equal_score_ties(self):
        class DuplicateEdges(CompoundTokenizer):
            def _edges(self, word, pos):
                rows = super()._edges(word, pos)
                return rows + rows

        model = DuplicateEdges(
            {"aa": 7, "aaa": 7, "aaaa": 7}, max_parts=7,
        )
        for k in (1, 2, 3, 8, 16):
            with self.subTest(k=k):
                self.assert_full_parity(model, "a"*18, max_k=k)

    def test_counterexample_44_characters_and_independent_widths(self):
        model = CompoundTokenizer({"aaaaa":15, "aaaaaa":16},
                                  max_parts=8, max_word_length=128)
        word = "a"*44
        self.assertNotEqual(model.analyze(word, top_k=1)[0].boundaries,
                            model.analyze(word, top_k=16)[0].boundaries)
        full = self.assert_full_parity(model, word)
        for k in (1, 2, 3, 8, 16):
            limited = compile_rank(model, word, strategy="ordered_score_floor",k=k)
            self.assertEqual(limited.ranked, full.ranked_top_k(k))

    def test_strict_dominance_reduces_key_materialization(self):
        model = CompoundTokenizer(
            {"aa":7, "aaa":11, "aaaa":11, "aaaaa":13},
            max_parts=6,
        )
        with patch.object(module, "_rank_key", wraps=module._rank_key) as fn:
            old = compile_rank(model, "a"*24)
            old_calls = fn.call_count
        with patch.object(module, "_rank_key", wraps=module._rank_key) as fn:
            new = compile_rank(model, "a"*24, strategy="ordered_score_floor")
            new_calls = fn.call_count
        self.assertEqual(old, new)
        self.assertLessEqual(new_calls, old_calls)

    def test_unicode_s_linker_elision_nul_emoji_unknown_and_whole(self):
        cases=[
            ({"skog":25,"väg":20},"skogsväg"),
            ({"arbete":25,"plats":20},"arbetsplats"),
            ({"räk":40,"smörgås":40},"räksmörgås"),
            ({"🐎🐎":40,"katt":40},"🐎🐎katt"),
            ({"a\x00":40,"katt":40},"a\x00katt"),
            ({"skog":25,"väg":20,"skogsväg":10},"skogsväg"),
            ({"skog":25},"okändhet"),
            ({"skog":25},""),
        ]
        for lexicon,word in cases:
            self.assert_full_parity(CompoundTokenizer(lexicon),word)

    def test_randomized_128_words_exact_result_and_all_widths(self):
        rng=random.Random(44044)
        model=CompoundTokenizer(
            {"aa":7,"aaa":8,"aab":13,"aba":4,"abb":5,
             "ba":6,"baa":2,"bab":9,"bba":5,"bb":3},
            max_parts=4,max_word_length=24,unknown_score=-100,
        )
        cases={"", "abababab"}
        while len(cases)<128:
            cases.add("".join(rng.choices("ab",k=rng.randrange(4,13))))
        for word in sorted(cases):
            with self.subTest(word=word):
                self.assert_full_parity(model,word)

    def test_full_exp034_cohorts_preserve_all_public_dataclasses(self):
        from experiments.stable_score_reuse.benchmark import cohorts
        for name,model,words,_ in cohorts():
            with self.subTest(arm=name):
                for word in words:
                    self.assert_full_parity(model,word)

    def test_exact_source_edge_walk_count_and_no_hidden_cache(self):
        class Counting(CompoundTokenizer):
            def __init__(self):
                super().__init__({"aa":7,"aaa":11},max_parts=8)
                self.calls=0

            def _edges(self,word,pos):
                self.calls+=1
                return super()._edges(word,pos)

        model=Counting()
        word="a"*20
        old=compile_rank(model,word)
        self.assertEqual(model.calls,len(word))
        new=compile_rank(model,word,strategy="ordered_score_floor")
        self.assertEqual(model.calls,2*len(word))
        self.assertEqual(old,new)
        for k in range(1,17):
            new.analysis_top_k(k)
        self.assertEqual(model.calls,2*len(word))

    def test_budget_and_input_admission_cannot_be_bypassed(self):
        model=CompoundTokenizer({"aa":7,"aaa":11},max_parts=8)
        for bad in (None,True,False,0,1,[], "score_floor","ordered_FAST"):
            with self.subTest(bad=repr(bad)),self.assertRaises(ValueError):
                compile_rank(model,"aaaaa",strategy=bad)
        for k in (0,-1,17,True):
            with self.assertRaises(ValueError):
                compile_rank(model,"aaaaa",strategy="ordered_score_floor",k=k)
        for limits in ({"max_edges":1},{"max_updates":1}):
            with self.subTest(limits=limits),self.assertRaisesRegex(
                ValueError,"budget_exceeded"
            ):
                compile_rank(model,"a"*18,strategy="ordered_score_floor",**limits)
        with self.assertRaises(ValueError):
            compile_rank(model,"aa\ud800",strategy="ordered_score_floor")

    def test_invalid_forged_source_edges_still_rejected(self):
        class Forged(CompoundTokenizer):
            def _edges(self, word, pos):
                rows = super()._edges(word, pos)
                if pos == 0:
                    return [(pos, rows[0][1])]
                return rows
        model=Forged({"aa":7,"aaa":11})
        with self.assertRaisesRegex(ValueError,"invalid source lexical candidate"):
            compile_rank(model,"aaaa",strategy="ordered_score_floor")


if __name__=="__main__":
    unittest.main()
