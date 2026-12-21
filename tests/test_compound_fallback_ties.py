"""Regression cases for exact ties between lexical analyses and the fallback."""

import math
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


class CompoundFallbackTies(unittest.TestCase):
    def test_fallback_order_is_independent_of_requested_width(self):
        gain = math.log1p(20)
        # With no whole-word bonus and a split penalty of exactly two,
        # both tie scores are representable without rounding the sum.
        for word, lexicon, tie in (
            ("aa", {"aa": 20}, gain),
            ("aabb", {"aa": 20, "bb": 20}, 2 * gain - 2),
        ):
            for threshold in (
                math.nextafter(tie, -math.inf),
                tie,
                math.nextafter(tie, math.inf),
            ):
                model = CompoundTokenizer(
                    lexicon, unknown_score=threshold, whole_bonus=0.0, split_penalty=2.0
                )
                for strategy in ("reference", "ordered", "ordered_prefix_keys"):
                    for reuse in (False, True):
                        with self.subTest(
                            word=word, threshold=threshold, strategy=strategy, reuse=reuse
                        ):
                            options = dict(beam_strategy=strategy, reuse_atomic_scores=reuse)
                            full = compile_stable_compound_rank(
                                model, word, max_k=16, **options
                            ).ranked
                            expected = ["unknown"]
                            if threshold <= tie:
                                expected.insert(0, "recognized")
                            self.assertEqual([x.analysis.status for x in full], expected)
                            if threshold == tie:
                                self.assertEqual(full[0].score_units, full[1].score_units)
                            # Recompile so pruning at a narrower width is exercised.
                            for k in range(1, 17):
                                actual = compile_stable_compound_rank(
                                    model, word, max_k=k, **options
                                ).ranked
                                self.assertEqual(actual, full[:k], f"max_k={k}")


if __name__ == "__main__":
    unittest.main()
