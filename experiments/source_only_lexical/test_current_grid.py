"""Current EXP022 controls, separate from the byte-pinned historical grid."""

from dataclasses import replace
import unittest

from experiments.source_only_lexical import test_lexical_source_grid as grid


class CurrentGridTests(unittest.TestCase):
    def test_graphs_rankings_and_actual_work(self):
        graphs = comparisons = 0
        for arm in grid.FIXTURE.ARMS:
            vocab, words = grid.FIXTURE.fixture(arm)
            models = [grid.configured(vocab, policy) for policy in grid.POLICIES]
            for word in words:
                with self.subTest(arm=arm, word=word):
                    baseline = grid.compile_stable_compound_rank(models[0], word)
                    source = grid.compile_compound_lexical_source(models[0], word)
                    self.assertEqual(source.source_edges, baseline.source_edges)
                    self.assertEqual(source.source_edge_count, baseline.source_edge_count)
                    self.assertEqual(source.byte_offsets, baseline.byte_offsets)
                    graphs += 1
                    for model, policy in zip(models, grid.POLICIES, strict=True):
                        fresh = grid.compile_stable_compound_rank(model, word)
                        previous = grid.rerank_compiled_lexical_lattice(baseline, policy)
                        reused = grid.rerank_lexical_source(source, policy)
                        self.assertEqual(fresh.atomic_score_evaluations, source.source_edge_count)
                        self.assertEqual(reused.atomic_score_evaluations, 0)
                        self.assertEqual(reused, previous)
                        self.assertEqual(reused, replace(fresh, atomic_score_evaluations=0))
                        self.assertTrue(all(r.analysis.verify_round_trip() for r in reused.ranked))
                        comparisons += 1
        self.assertEqual((graphs, comparisons), (192, 576))
