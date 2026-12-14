"""EXP046: independent full-public-result controls for incremental exact rank keys.

No publisher input or trained model. These cases test complete exact
numerical/tie/source identity, including graph work counters and UTF-8 bytes.
"""
from dataclasses import FrozenInstanceError
import random
import unittest
from unittest.mock import patch

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine import stable_compound_rank as exact


def compile_rank(model, word, *, strategy="ordered", reuse=False, k=16, **kw):
    return exact.compile_stable_compound_rank(
        model, word, beam_strategy=strategy, max_k=k,
        reuse_atomic_scores=reuse, **kw,
    )


class IncrementalExactKeyTests(unittest.TestCase):
    def assert_full_parity(self, model, word, *, k=16):
        for reuse in (False, True):
            with self.subTest(word=repr(word), reuse=reuse, k=k):
                reference = compile_rank(model, word, strategy="reference",
                                         reuse=reuse, k=k)
                ordered = compile_rank(model, word, reuse=reuse, k=k)
                candidate = compile_rank(model, word,
                                         strategy="ordered_prefix_keys",
                                         reuse=reuse, k=k)
                self.assertEqual(candidate, ordered)
                self.assertEqual(candidate, reference)
                self.assertEqual(candidate.source_edges, reference.source_edges)
                self.assertEqual(candidate.examined_updates, reference.examined_updates)
                self.assertEqual(candidate.atomic_score_evaluations,
                                 reference.atomic_score_evaluations)
                self.assertEqual(candidate.byte_offsets[-1],
                                 len(word.encode("utf-8")))
                self.assertTrue(all(x.analysis.verify_round_trip()
                                    for x in candidate.ranked))
                for depth in range(1, k + 1):
                    self.assertEqual(candidate.ranked_top_k(depth),
                                     reference.ranked_top_k(depth))
        return candidate

    def test_exact_floating_width_counterexample(self):
        model = CompoundTokenizer({"aaaaa":15,"aaaaaa":16},
                                  max_parts=8,max_word_length=128)
        word = "a"*44
        self.assertNotEqual(model.analyze(word, top_k=1)[0].boundaries,
                            model.analyze(word, top_k=16)[0].boundaries)
        full = self.assert_full_parity(model, word)
        for k in (1, 2, 3, 8, 16):
            reduced = self.assert_full_parity(model, word, k=k)
            self.assertEqual(reduced.ranked, full.ranked_top_k(k))

    def test_duplicate_equal_rank_key_edges_and_tie_capacity(self):
        class Duplicated(CompoundTokenizer):
            def _edges(self, word, offset):
                rows = super()._edges(word,offset)
                return rows + rows

        model = Duplicated({"aa":7,"aaa":7,"aaaa":7},max_parts=7)
        for k in (1, 2, 3, 8, 16):
            with self.subTest(k=k):
                original = self.assert_full_parity(model, "a"*18, k=k)
                self.assertGreater(original.source_edge_count, 18)

    def test_swedish_linker_elision_combining_emoji_and_nul(self):
        cases=[
            ({"skog":25,"väg":20},"skogsväg"),
            ({"arbete":25,"plats":20},"arbetsplats"),
            ({"räk":40,"smörgås":40},"räksmörgås"),
            ({"🐎🐎":40,"katt":40},"🐎🐎katt"),
            ({"a\x00":40,"katt":40},"a\x00katt"),
            ({"å":40,"a":40},"åa"),  # unknown/unsupported short lexeme control
            ({"skog":25,"väg":20,"skogsväg":10},"skogsväg"),
            ({"skog":25},"okänd"),
            ({"skog":25},""),
        ]
        for lexicon,word in cases:
            if "å" in lexicon or "a" in lexicon:
                # The original lexicon correctly rejects one-codepoint roots;
                # use a valid lexicon while exercising the same input word.
                lexicon={"åk":40,"åk":40}
            with self.subTest(word=repr(word)):
                self.assert_full_parity(CompoundTokenizer(lexicon),word)

    def test_randomized_independent_words_with_untouched_reference(self):
        rng=random.Random(46046)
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

    def test_all_original_exp034_cohorts_remain_exact(self):
        from experiments.stable_score_reuse.benchmark import cohorts
        for arm,model,words,_ in cohorts():
            with self.subTest(arm=arm):
                for word in words:
                    self.assert_full_parity(model,word)

    def test_single_source_scan_and_reuse_without_more_trie_work(self):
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
        new=compile_rank(model,word,strategy="ordered_prefix_keys")
        self.assertEqual(model.calls,2*len(word))
        self.assertEqual(new,old)
        for k in (1,2,3,8,16):
            new.analysis_top_k(k)
        self.assertEqual(model.calls,2*len(word))

    def test_original_rank_key_is_exactly_extended(self):
        model=CompoundTokenizer({"aa":7,"aaa":11},max_parts=6)
        word="a"*12
        plan=compile_rank(model,word,strategy="ordered_prefix_keys")
        for candidate in plan.ranked:
            if candidate.analysis.status!="recognized":
                continue
            pieces=candidate.analysis.pieces
            original_key=(
                -candidate.score_units,len(pieces),
                tuple((p.start,p.end,p.lexeme,p.linker,p.edit) for p in pieces),
            )
            # Public analysis fields contain the original path identity and
            # exact source score, so this reconstructs the true full rank key.
            edges=[]
            for piece in pieces:
                match=[e for e in plan.source_edges[piece.start]
                       if e.start==piece.start and e.end==piece.end
                       and e.lexeme==piece.lexeme and e.linker==piece.linker
                       and e.edit==piece.edit]
                self.assertTrue(match)
                edges.append(match[0])
            self.assertEqual(exact._rank_key((candidate.score_units,tuple(edges))),
                             original_key)

    def test_work_budget_and_input_validation_fail_closed(self):
        model=CompoundTokenizer({"aa":7,"aaa":11},max_parts=8)
        for bad in (None,True,False,0,1,[], "ORDERED_PREFIX_KEYS","prefix"):
            with self.subTest(bad=repr(bad)),self.assertRaises(ValueError):
                compile_rank(model,"aaaaa",strategy=bad)
        for k in (0,-1,17,True):
            with self.assertRaises(ValueError):
                compile_rank(model,"aaaaa",strategy="ordered_prefix_keys",k=k)
        for limits in ({"max_edges":1},{"max_updates":1}):
            with self.subTest(limits=limits),self.assertRaisesRegex(
                ValueError,"budget_exceeded"
            ):
                compile_rank(model,"a"*18,strategy="ordered_prefix_keys",**limits)
        with self.assertRaises(ValueError):
            compile_rank(model,"aa\ud800",strategy="ordered_prefix_keys")
        with self.assertRaises(TypeError):
            compile_rank(model,b"aa",strategy="ordered_prefix_keys")

    def test_forged_source_structure_rejected(self):
        class Forged(CompoundTokenizer):
            def _edges(self,word,pos):
                rows=super()._edges(word,pos)
                if pos==0:
                    return [(pos,rows[0][1])]
                return rows
        with self.assertRaisesRegex(ValueError,"invalid source lexical candidate"):
            compile_rank(Forged({"aa":7,"aaa":11}),"aaaa",
                         strategy="ordered_prefix_keys")

    def test_immutable_public_results_and_fewer_key_builds(self):
        model=CompoundTokenizer({"aa":7,"aaa":11,"aaaa":11,"aaaaa":13},
                                max_parts=6)
        with patch.object(exact,"_rank_key",wraps=exact._rank_key) as spy:
            ordered=compile_rank(model,"a"*24,strategy="ordered")
            original_calls=spy.call_count
        with patch.object(exact,"_rank_key",wraps=exact._rank_key) as spy:
            prefix=compile_rank(model,"a"*24,strategy="ordered_prefix_keys")
            prefix_calls=spy.call_count
        self.assertEqual(prefix,ordered)
        self.assertLess(prefix_calls,original_calls)
        with self.assertRaises(FrozenInstanceError):
            prefix.examined_updates=0


if __name__=="__main__":
    unittest.main()
