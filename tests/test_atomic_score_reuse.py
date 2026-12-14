"""EXP034: independent parity, source-work and negative controls for exact units."""

import random
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


def _fingerprint(plan):
    """Compare every public result except the intentionally different work count."""
    return (plan.word, plan.source_edges, plan.ranked,
            plan.source_edge_count, plan.examined_updates,
            plan.max_k, plan.byte_offsets)


class AtomicScoreReuseTests(unittest.TestCase):
    def assert_parity(self, splitter, word, *, max_k=16):
        before = compile_stable_compound_rank(splitter, word, max_k=max_k)
        reused = compile_stable_compound_rank(
            splitter, word, max_k=max_k, reuse_atomic_scores=True,
        )
        self.assertEqual(_fingerprint(before), _fingerprint(reused))
        for k in range(1, max_k + 1):
            self.assertEqual(before.ranked_top_k(k), reused.ranked_top_k(k))
            self.assertEqual(before.analysis_top_k(k), reused.analysis_top_k(k))
        self.assertTrue(all(a.analysis.verify_round_trip() for a in reused.ranked))
        weights = {edge.frequency for row in reused.source_edges for edge in row}
        self.assertEqual(before.atomic_score_evaluations, before.source_edge_count)
        self.assertEqual(reused.atomic_score_evaluations, len(weights))
        self.assertLessEqual(reused.atomic_score_evaluations, before.atomic_score_evaluations)
        return before, reused

    def test_dense_repeated_weights_keep_exact_results(self):
        lexicon = {"aa": 7, "aaa": 11, "aaaa": 11, "aaaaa": 13}
        model = CompoundTokenizer(lexicon, max_parts=6)
        before, reused = self.assert_parity(model, "a" * 24)
        self.assertGreater(before.source_edge_count, 20)
        self.assertEqual(reused.atomic_score_evaluations, 3)
        self.assertLess(reused.atomic_score_evaluations, before.atomic_score_evaluations)

    def test_empty_unknown_and_sweden_unicode_no_rescans(self):
        cases = [
            ({"skog":25, "väg":20}, "skogsväg"),
            ({"arbete":25, "plats":20}, "arbetsplats"),
            ({"räk":40, "smörgås":40}, "räksmörgås"),
            ({"🐎🐎":40, "katt":40}, "🐎🐎katt"),
            ({"a\\x00":40, "katt":40}, "a\\x00katt"),
            ({"skog":25}, "unlikely"),
            ({"skog":25}, ""),
        ]
        for lexicon, word in cases:
            word = word.replace("\\x00", "\x00")
            lexicon = {key.replace("\\x00", "\x00"): v for key, v in lexicon.items()}
            with self.subTest(word=repr(word)):
                before, reused = self.assert_parity(CompoundTokenizer(lexicon), word)
                self.assertEqual(before.byte_offsets[-1], len(word.encode("utf-8")))
                if not word:
                    self.assertEqual(reused.atomic_score_evaluations, 0)
                    self.assertEqual(reused.source_edge_count, 0)

    def test_distinct_weights_negative_control_has_no_computation_savings(self):
        model = CompoundTokenizer(
            {f"x{i:03d}": i + 1.25 for i in range(16)},
            max_parts=8, allow_s=False, allow_drop_e_s=False,
        )
        word = "".join(f"x{i:03d}" for i in range(8))
        before, reused = self.assert_parity(model, word)
        self.assertEqual(before.atomic_score_evaluations,
                         reused.atomic_score_evaluations)
        self.assertEqual(reused.source_edge_count, 8)

    def test_one_edges_call_per_position_in_each_mode(self):
        class Count(CompoundTokenizer):
            def __init__(self):
                super().__init__({"aa":7, "aaa":11}, max_parts=8)
                self.calls = 0

            def _edges(self, word, offset):
                self.calls += 1
                return super()._edges(word, offset)

        model = Count()
        word = "a" * 22
        first = compile_stable_compound_rank(model, word)
        self.assertEqual(model.calls, len(word))
        second = compile_stable_compound_rank(model, word, reuse_atomic_scores=True)
        self.assertEqual(model.calls, 2 * len(word))
        self.assertEqual(_fingerprint(first), _fingerprint(second))
        for k in (1, 3, 8, 16):
            second.analysis_top_k(k)
        self.assertEqual(model.calls, 2 * len(word))

    def test_invalid_budget_and_flag_are_not_silently_admitted(self):
        model = CompoundTokenizer({"aa": 7, "aaa": 11})
        for bad in (None, 0, 1, [], "yes", object()):
            with self.subTest(bad=repr(bad)), self.assertRaises(TypeError):
                compile_stable_compound_rank(
                    model, "aaaaaa", reuse_atomic_scores=bad,
                )
        for limit in ({"max_edges":1}, {"max_updates":1}):
            with self.subTest(limit=limit), self.assertRaisesRegex(
                ValueError, "budget_exceeded"
            ):
                compile_stable_compound_rank(
                    model, "aaaaaa", reuse_atomic_scores=True, **limit,
                )
        with self.assertRaises(ValueError):
            compile_stable_compound_rank(
                model, "aa\ud800", reuse_atomic_scores=True,
            )

    def test_randomized_parity_all_candidate_depths(self):
        rng = random.Random(34034)
        model = CompoundTokenizer(
            {"aa":7, "aaa":8, "aab":13, "aba":4, "abb":5,
             "ba":6, "baa":2, "bab":9, "bba":5, "bb":3},
            max_parts=4, max_word_length=24, unknown_score=-100,
        )
        cases = {"", "aaaaa", "abababab"}
        while len(cases) < 128:
            cases.add("".join(rng.choices("ab", k=rng.randrange(4,13))))
        for word in sorted(cases):
            with self.subTest(word=word):
                self.assert_parity(model, word)

    def test_no_cache_survives_multiple_compilations(self):
        class VariableWeight(CompoundTokenizer):
            def __init__(self):
                super().__init__({"aa":7}, allow_s=False, max_parts=6)
                self.source_frequency = 7.

            def _edges(self, word, pos):
                from dataclasses import replace
                return [(end, replace(entry, frequency=self.source_frequency))
                        for end, entry in super()._edges(word, pos)]

        model = VariableWeight()
        first = compile_stable_compound_rank(model, "aaaa",
                                             reuse_atomic_scores=True)
        model.source_frequency = 99.
        second = compile_stable_compound_rank(model, "aaaa",
                                              reuse_atomic_scores=True)
        self.assertNotEqual(first.source_edges, second.source_edges)
        self.assertNotEqual(first.ranked[0].score_units,
                            second.ranked[0].score_units)
        self.assertEqual(first.atomic_score_evaluations, 1)
        self.assertEqual(second.atomic_score_evaluations, 1)


if __name__ == "__main__":
    unittest.main()
