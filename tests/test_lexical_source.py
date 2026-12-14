"""EXP022: independent public type/Unicode/scan/budget guards for source-only graphs."""

from dataclasses import FrozenInstanceError, replace
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.lexical_source import (
    CompiledLexicalSource, compile_compound_lexical_source, rerank_lexical_source,
)
from tokenizer_engine.policy_lattice_rerank import CompoundScorePolicy
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


class SourceOnlyContracts(unittest.TestCase):
    def test_exact_lexical_graph_without_eager_ranking(self):
        for word, vocab in (
            ("skogsväg", {"skog": 40, "väg": 25}),
            ("räksmörgås", {"räk": 25, "smörgås": 30}),
            ("", {}),
            ("no_match", {}),
            ("a\x00b", {}),
            ("🐎🐎katt", {"🐎🐎": 10, "katt": 15}),
            ("skogsarbete", {"skog": 30, "arbete": 20}),
        ):
            with self.subTest(word=repr(word)):
                model = CompoundTokenizer(vocab, max_parts=8)
                source = compile_compound_lexical_source(model, word)
                baseline = compile_stable_compound_rank(model, word)
                self.assertIsInstance(source, CompiledLexicalSource)
                self.assertFalse(hasattr(source, "ranked"))
                self.assertEqual(source.source_edges, baseline.source_edges)
                self.assertEqual(source.source_edge_count, baseline.source_edge_count)
                self.assertEqual(source.byte_offsets, baseline.byte_offsets)
                result = rerank_lexical_source(
                    source, CompoundScorePolicy.from_splitter(model)
                )
                # Equivalent lexical decisions need NOT imply equal physical
                # score-evaluation work. EXP022 computes each atomic term
                # during source preparation, then reuses it at ranking time.
                # A direct compiler computes those atoms in its own call.
                self.assertEqual(result.word, baseline.word)
                self.assertEqual(result.source_edges, baseline.source_edges)
                self.assertEqual(result.ranked, baseline.ranked)
                self.assertEqual(result.source_edge_count, baseline.source_edge_count)
                self.assertEqual(result.examined_updates, baseline.examined_updates)
                self.assertEqual(result.max_k, baseline.max_k)
                self.assertEqual(result.byte_offsets, baseline.byte_offsets)
                self.assertEqual(result.atomic_score_evaluations, 0)
                self.assertEqual(
                    baseline.atomic_score_evaluations, baseline.source_edge_count
                )
                self.assertTrue(all(c.analysis.verify_round_trip() for c in result.ranked))

    def test_scan_source_once_and_reuse_at_different_k_and_policies(self):
        class Counting(CompoundTokenizer):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.calls = 0

            def _edges(self, word, offset):
                self.calls += 1
                return super()._edges(word, offset)

        model = Counting({"aaa": 25, "aaaa": 11, "aaaaa": 8}, max_parts=8)
        word = "a" * 24
        source = compile_compound_lexical_source(model, word)
        self.assertEqual(model.calls, len(word))
        prior_edges = source.source_edges
        for parts in (2, 4, 8):
            policy = CompoundScorePolicy(max_parts=parts)
            full = rerank_lexical_source(source, policy, max_k=16)
            for k in (1, 3, 8, 16):
                small = rerank_lexical_source(source, policy, max_k=k)
                self.assertEqual(small.ranked, full.ranked_top_k(k))
                self.assertEqual(model.calls, len(word))
                self.assertEqual(source.source_edges, prior_edges)

    def test_input_and_budget_fail_closed(self):
        model = CompoundTokenizer({"aa": 20, "aaa": 10})
        for item, word, kwargs, kind in (
            (object(), "aaaa", {}, TypeError),
            (model, object(), {}, TypeError),
            (model, "a" * 4097, {}, ValueError),
            (model, "aaaa", {"max_edges": True}, ValueError),
            (model, "aaaa", {"max_edges": 0}, ValueError),
            (model, "aaaa", {"max_edges": 1}, ValueError),
            (model, "\ud800", {}, ValueError),
        ):
            with self.subTest(value=repr(word)), self.assertRaises(kind):
                compile_compound_lexical_source(item, word, **kwargs)

        src = compile_compound_lexical_source(model, "aaaa")
        policy = CompoundScorePolicy.from_splitter(model)
        for kwargs in ({"max_k": 0}, {"max_k": True},
                       {"max_updates": 0}, {"max_updates": 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                rerank_lexical_source(src, policy, **kwargs)

    def test_forged_source_rejected_without_scanner_or_ranked_paths(self):
        model = CompoundTokenizer({"skog": 40, "väg": 25})
        src = compile_compound_lexical_source(model, "skogsväg")
        with self.assertRaises(FrozenInstanceError):
            src.word = "changed"
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            replace(src, byte_offsets=tuple(0 for _ in src.byte_offsets))
        with self.assertRaisesRegex(ValueError, "accounting|count"):
            replace(src, source_edge_count=src.source_edge_count + 1)
        with self.assertRaisesRegex(ValueError, "dimensions"):
            replace(src, source_edges=())
        with self.assertRaisesRegex(ValueError, "terminal"):
            replace(src, source_edges=src.source_edges[:-1] + (src.source_edges[0],))
        first = list(src.source_edges[0])
        first[0] = replace(first[0], end=len(src.word) + 1)
        with self.assertRaisesRegex(ValueError, "malformed"):
            replace(src, source_edges=(tuple(first),) + src.source_edges[1:])
        with self.assertRaises(TypeError):
            rerank_lexical_source(object(), CompoundScorePolicy())

    def test_score_policy_and_max_parts_can_change_without_new_source(self):
        model = CompoundTokenizer(
            {"aa": 9, "aaa": 5, "aaaa": 20, "aaaaa": 100}, max_parts=8
        )
        word = "a" * 15
        src = compile_compound_lexical_source(model, word)
        for max_parts, split_penalty in ((2, 0.1), (3, 2.0), (8, 7.0)):
            p = CompoundScorePolicy(max_parts=max_parts, split_penalty=split_penalty)
            reranked = rerank_lexical_source(src, p, max_k=16)
            reference = compile_stable_compound_rank(
                CompoundTokenizer(
                    {"aa": 9, "aaa": 5, "aaaa": 20, "aaaaa": 100},
                    max_parts=max_parts, split_penalty=split_penalty,
                ),
                word,
                max_k=16,
            )
            self.assertEqual(reranked.ranked, reference.ranked)
            self.assertEqual(reranked.examined_updates, reference.examined_updates)


if __name__ == "__main__":
    unittest.main()
