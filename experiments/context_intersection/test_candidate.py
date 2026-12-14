"""EXP036 exact-score candidate tests without altering current public APIs."""
from itertools import product
import math
import unittest

from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.context_sets import (
    CompiledContextSets, compare_compiled_contexts, compile_context_sets,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from experiments.context_set_reuse.benchmark import (
    TEXTS, PAIRS, make_prepared, independent,
)
from experiments.context_intersection.candidate import compare_compiled_native


class NativeIntersectionTests(unittest.TestCase):
    def test_exact_512_frozen_pairs(self):
        src = make_prepared()
        comp = tuple(compile_context_sets(x) for x in src)
        checks = 0
        for i, j in PAIRS:
            for a, b in ((i, j), (j, i)):
                expected = compare_prepared_contexts(src[a], src[b])
                self.assertEqual(
                    compare_compiled_native(comp[a], comp[b]), expected
                )
                self.assertEqual(
                    compare_compiled_contexts(comp[a], comp[b]), expected
                )
                self.assertEqual(expected.vector, independent(src[a], src[b]))
                checks += 1
        self.assertEqual(checks, 512)

    def test_unicode_multiword_empty_and_nul(self):
        texts = (
            ("bilade", "bilade"),
            ("🐎\x00bilade", "bilade"),
            ("bilade\x00🐎", "bilade"),
            ("Det gamla källar-golvet blev bilat upp.", "källar-golvet"),
            ("Åsa bilade till Europa 🐎.", "bilade"),
            ("Åsa bilade upp källargolvet.", "bilade"),
        )
        items = []
        for text, focus in texts:
            d = ContextDocument.from_text(text)
            start = text.index(focus)
            items.append(compile_context_sets(
                prepare_mention_context(
                    d, TextSpan(start, start + len(focus), focus))))
        for a,b in product(items,repeat=2):
            expected=compare_prepared_contexts(a.source,b.source)
            got=compare_compiled_native(a,b)
            self.assertEqual(got,expected)
            self.assertTrue(all(0 <= x <= 1 and math.isfinite(x)
                                for x in got.vector))

    def test_public_evidence_and_repetition_unchanged(self):
        src=make_prepared()
        a,b=compile_context_sets(src[0]),compile_context_sets(src[11])
        self.assertIs(a.source,src[0])
        self.assertIsInstance(a.window_token_set,frozenset)
        expected=compare_compiled_contexts(a,b)
        for _ in range(100):
            self.assertEqual(compare_compiled_native(a,b),expected)
            self.assertEqual(compare_compiled_native(b,a),expected)

    def test_invalid_args_rejected(self):
        src=make_prepared()
        a=compile_context_sets(src[0])
        with self.assertRaises(TypeError):
            compare_compiled_native(a,src[0])
        with self.assertRaises(TypeError):
            compare_compiled_native(None,a)

    def test_input_fixture_is_the_frozen_original(self):
        self.assertEqual(len(TEXTS),64)
        self.assertEqual(len(PAIRS),256)
        self.assertEqual(PAIRS[0],(0,11))
        self.assertEqual(PAIRS[255],(63,(17*255+11)%64))


if __name__ == "__main__":
    unittest.main()
