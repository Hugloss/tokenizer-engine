"""EXP022: complete preregistered 192 source + 576 policy ranking comparisons.

This test reuses the already frozen EXP018 fixture generator by path and does
not edit that generator, EXP020 code, model fit or any natural-language data.
"""
import importlib.util
from pathlib import Path
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.lexical_source import (
    compile_compound_lexical_source, rerank_lexical_source,
)
from tokenizer_engine.policy_lattice_rerank import (
    CompoundScorePolicy, rerank_compiled_lexical_lattice,
)
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


def _frozen_source_fixture():
    path = (Path(__file__).resolve().parents[1] /
            "policy_lattice_reuse" / "stable_benchmark_source.py")
    spec = importlib.util.spec_from_file_location("_exp022_source_fixture", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("frozen EXP018 fixture unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FIXTURE = _frozen_source_fixture()
POLICIES = (
    CompoundScorePolicy(8, 2.0, 0.8, 0.5, 1.5, 0.0),
    CompoundScorePolicy(8, 1.5, 1.2, 0.6, 1.1, 0.0),
    CompoundScorePolicy(8, 3.0, 0.4, 1.0, 1.5, -1.0),
)


def configured(vocab, policy):
    return CompoundTokenizer(
        vocab, max_parts=policy.max_parts, max_word_length=128,
        split_penalty=policy.split_penalty,
        linker_penalty=policy.linker_penalty,
        edit_penalty=policy.edit_penalty,
        whole_bonus=policy.whole_bonus,
        unknown_score=policy.unknown_score,
    )


class PreregisteredGrid(unittest.TestCase):
    def test_exact_192_source_graphs_and_576_policy_results(self):
        comparisons = 0
        source_count = 0
        self.assertEqual(FIXTURE.ARMS,
                         ("sparse_swedish_style", "medium_ab", "dense_ties"))
        self.assertEqual(FIXTURE.WORDS, 64)
        for arm in FIXTURE.ARMS:
            vocab, words = FIXTURE.fixture(arm)
            models = [configured(vocab, p) for p in POLICIES]
            for word in words:
                with self.subTest(arm=arm, word=word):
                    baseline_source = compile_stable_compound_rank(models[0], word)
                    source = compile_compound_lexical_source(models[0], word)
                    self.assertEqual(source.source_edges, baseline_source.source_edges)
                    self.assertEqual(source.source_edge_count, baseline_source.source_edge_count)
                    self.assertEqual(source.byte_offsets, baseline_source.byte_offsets)
                    source_count += 1
                    for model, policy in zip(models, POLICIES):
                        fresh = compile_stable_compound_rank(model, word)
                        previous_rerank = rerank_compiled_lexical_lattice(
                            baseline_source, policy
                        )
                        new = rerank_lexical_source(source, policy)
                        self.assertEqual(new, fresh)
                        self.assertEqual(new, previous_rerank)
                        self.assertTrue(all(r.analysis.verify_round_trip()
                                            for r in new.ranked))
                        comparisons += 1
        self.assertEqual((source_count, comparisons), (192, 576))


if __name__ == "__main__":
    unittest.main()
