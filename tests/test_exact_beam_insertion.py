"""EXP039 independent exact-dyadic ordered-beam parity and adversarial checks.

Synthetic only. Full dataclass equality tests preservation of every public
source edge, exact score unit, byte/codepoint offset and work counter.
"""
from dataclasses import FrozenInstanceError
import random
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


def _compile(model, word, *, strategy="reference", reuse=False, top_k=16, **kw):
    return compile_stable_compound_rank(
        model, word, max_k=top_k, beam_strategy=strategy,
        reuse_atomic_scores=reuse, **kw,
    )


class OrderedExactBeamTests(unittest.TestCase):
    def assert_parity(self, model, word, *, top_k=16):
        for reuse in (False, True):
            with self.subTest(word=repr(word), reuse_atomic_scores=reuse):
                original = _compile(model, word, reuse=reuse, top_k=top_k)
                optimized = _compile(model, word, strategy="ordered",
                                     reuse=reuse, top_k=top_k)
                self.assertEqual(original, optimized)
                self.assertEqual(original.source_edges, optimized.source_edges)
                self.assertEqual(original.examined_updates, optimized.examined_updates)
                self.assertEqual(original.atomic_score_evaluations,
                                 optimized.atomic_score_evaluations)
                self.assertEqual(optimized.byte_offsets[-1],
                                 len(word.encode("utf-8")))
                self.assertTrue(all(x.analysis.verify_round_trip()
                                    for x in optimized.ranked))
                for k in range(1, top_k + 1):
                    self.assertEqual(original.ranked_top_k(k),
                                     optimized.ranked_top_k(k))
                    self.assertEqual(original.analysis_top_k(k),
                                     optimized.analysis_top_k(k))
        return optimized

    def test_exact_frozen_repeated_44_character_counterexample(self):
        lexicon = {"aaaaa": 15, "aaaaaa": 16}
        model = CompoundTokenizer(lexicon, max_parts=8, max_word_length=128)
        self.assertNotEqual(model.analyze("a"*44, top_k=1)[0].boundaries,
                            model.analyze("a"*44, top_k=16)[0].boundaries)
        self.assert_parity(model, "a"*44)
        for k in (1, 2, 3, 8, 16):
            # Also compare independently compiled limited k-beams.
            original = _compile(model, "a"*44, top_k=k)
            ordered = _compile(model, "a"*44, strategy="ordered", top_k=k)
            self.assertEqual(ordered, original)

    def test_duplicate_source_edges_preserve_stable_equal_key_order(self):
        class DuplicateEdges(CompoundTokenizer):
            def _edges(self, word, offset):
                rows = super()._edges(word, offset)
                return rows + rows

        model = DuplicateEdges({"aa":7, "aaa":7}, max_parts=6)
        row = self.assert_parity(model, "a"*15)
        self.assertGreater(row.source_edge_count, len("a"*15))
        self.assertGreater(row.examined_updates, row.source_edge_count)

    def test_unicode_linker_elision_nul_emoji_and_unknown(self):
        cases = [
            ({"skog":25, "väg":20}, "skogsväg"),
            ({"arbete":25, "plats":20}, "arbetsplats"),
            ({"räk":40, "smörgås":40}, "räksmörgås"),
            ({"🐎🐎":40, "katt":40}, "🐎🐎katt"),
            ({"a\x00":40, "katt":40}, "a\x00katt"),
            ({"skog":25, "väg":20}, "skog"),
            ({"skog":25, "väg":20}, "okänt"),
            ({"skog":25}, ""),
        ]
        for lexicon, word in cases:
            self.assert_parity(CompoundTokenizer(lexicon), word)

    def test_exact_boolean_and_strategy_admission(self):
        model = CompoundTokenizer({"aa":7, "aaa":11})
        for bad in (None, True, False, 0, 1, [], "cached", "ORDERED"):
            with self.subTest(bad=repr(bad)), self.assertRaises(ValueError):
                _compile(model, "aaaaa", strategy=bad)
        for k in (0, 17, False):
            with self.assertRaises(ValueError):
                _compile(model, "aaaaa", top_k=k, strategy="ordered")
        for kwargs in ({"max_edges":1}, {"max_updates":1}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(
                ValueError, "budget_exceeded"
            ):
                _compile(model, "aaaaaa", strategy="ordered", **kwargs)
        with self.assertRaises(ValueError):
            _compile(model, "aa\ud800", strategy="ordered")

    def test_one_trie_walk_per_codepoint_no_hidden_cached_state(self):
        class Counting(CompoundTokenizer):
            def __init__(self):
                super().__init__({"aa":7, "aaa":11}, max_parts=7)
                self.calls = 0

            def _edges(self, word, pos):
                self.calls += 1
                return super()._edges(word, pos)

        model = Counting()
        word = "a"*22
        original = _compile(model, word)
        self.assertEqual(model.calls, len(word))
        ordered = _compile(model, word, strategy="ordered")
        self.assertEqual(model.calls, 2*len(word))
        self.assertEqual(original, ordered)
        for k in (1,3,8,16):
            ordered.ranked_top_k(k)
        self.assertEqual(model.calls, 2*len(word))

    def test_randomized_independent_width_and_full_dataclass_parity(self):
        rng = random.Random(39039)
        model = CompoundTokenizer(
            {"aa":7,"aaa":8,"aab":13,"aba":4,"abb":5,
             "ba":6,"baa":2,"bab":9,"bba":5,"bb":3},
            max_parts=4, max_word_length=24, unknown_score=-100,
        )
        cases = {"", "aaaaa", "abababab"}
        while len(cases)<128:
            cases.add("".join(rng.choices("ab", k=rng.randrange(4,13))))
        for word in sorted(cases):
            with self.subTest(word=word):
                self.assert_parity(model, word)
        for word in sorted(cases)[:20]:
            full = _compile(model, word, strategy="ordered")
            for k in (1,2,3,8,16):
                self.assertEqual(
                    _compile(model, word, strategy="ordered", top_k=k).ranked,
                    full.ranked_top_k(k),
                )

    def test_repeated_frozen_exp034_workloads_exact_equality(self):
        from experiments.stable_score_reuse.benchmark import cohorts
        for name, model, words, _ in cohorts():
            with self.subTest(arm=name):
                # Full frozen 64-word synthetic arms, all work counters.
                for word in words:
                    self.assert_parity(model, word)

    def test_immutable_result_and_source_offsets(self):
        model = CompoundTokenizer({"åä":11, "ön":7})
        result = _compile(model, "åäön", strategy="ordered")
        with self.assertRaises(FrozenInstanceError):
            result.examined_updates = 0
        self.assertEqual(result.byte_offsets, (0,2,4,6,7))
        self.assertEqual(result, _compile(model, "åäön"))


if __name__ == "__main__":
    unittest.main()
