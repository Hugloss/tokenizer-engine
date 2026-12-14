"""EXP032 independent exact pair-feature and no-rescan tests."""

from dataclasses import FrozenInstanceError, replace
from itertools import product
from unittest.mock import patch
import math
import unittest

from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.context_sets import (
    CompiledContextSets, compile_context_sets, compare_compiled_contexts,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


LEFT = ("Åsa", "skog", "snö", "väg", "🐎", "bok", "träd", "stål")
RIGHT = ("Europa", "källargolvet", "upp", "hem", "🐎", "snö", "väg", "bok")


def prepared(text, focus="bilade"):
    document = ContextDocument.from_text(text)
    start = text.index(focus)
    return prepare_mention_context(
        document, TextSpan(start, start + len(focus), focus)
    )


def independent(a, b):
    def overlap(x, y):
        left, right = set(x), set(y)
        return len(left & right)/len(left | right) if left or right else 0.0
    return (
        overlap(a.full_tokens, b.full_tokens),
        overlap(a.window_tokens, b.window_tokens),
        float(a.left_neighbor is not None and a.left_neighbor == b.left_neighbor),
        float(a.right_neighbor is not None and a.right_neighbor == b.right_neighbor),
        overlap(a.local_bigrams, b.local_bigrams),
        overlap(a.local_char_trigrams, b.local_char_trigrams),
        float(a.focus_casefold == b.focus_casefold),
        abs(len(a.window_tokens)-len(b.window_tokens))/max(1, len(a.window_tokens), len(b.window_tokens)),
        abs(a.relative_focus_position-b.relative_focus_position),
    )


class CompiledContextSetContracts(unittest.TestCase):
    def test_exact_256_pairs_with_reverse_and_reference(self):
        cases = tuple(prepared(f"{l} bilade till {r} 🐎.")
                      for l, r in product(LEFT, RIGHT))
        compiled = tuple(compile_context_sets(x) for x in cases)
        self.assertEqual(len(cases), 64)
        checks = 0
        for i in range(256):
            j, k = i % 64, (17*i + 11) % 64
            for x, y in ((j, k), (k, j)):
                actual = compare_compiled_contexts(compiled[x], compiled[y])
                self.assertEqual(actual, compare_prepared_contexts(cases[x], cases[y]))
                self.assertEqual(actual.vector, independent(cases[x], cases[y]))
                self.assertTrue(all(math.isfinite(z) and 0 <= z <= 1
                                    for z in actual.vector))
                checks += 1
        self.assertEqual(checks, 512)

    def test_original_frozen_evidence_is_public(self):
        source = prepared("Åsa bilade upp källargolvet 🐎.")
        compiled = compile_context_sets(source)
        self.assertIs(compiled.source, source)
        self.assertEqual(compiled.source.document_sha256, source.document_sha256)
        self.assertEqual(compiled.source.byte_start, len("Åsa ".encode()))
        for name, items in (
            ("full_token_set", source.full_tokens),
            ("window_token_set", source.window_tokens),
            ("local_bigram_set", source.local_bigrams),
            ("local_char_trigram_set", source.local_char_trigrams),
        ):
            self.assertEqual(getattr(compiled, name), frozenset(items))
        with self.assertRaises((AttributeError, FrozenInstanceError)):
            compiled.full_token_set = frozenset()
        with self.assertRaises(AttributeError):
            compiled.window_token_set.add("changed")
        self.assertEqual(compiled, compile_context_sets(source))

    def test_empty_punctuation_multiword_nul_and_unicode(self):
        cases = (
            prepared("bilade"),
            prepared("🐎\x00bilade"),
            prepared("bilade\x00🐎"),
            prepared("Det gamla källar-golvet blev bilat upp.", "källar-golvet"),
            prepared("Åsa bilade till Europa 🐎."),
            prepared("Åsa bilade upp källargolvet."),
        )
        for a, b in product(cases, repeat=2):
            self.assertEqual(compare_compiled_contexts(
                compile_context_sets(a), compile_context_sets(b)
            ), compare_prepared_contexts(a, b))
        self.assertEqual(compare_compiled_contexts(
            compile_context_sets(cases[0]), compile_context_sets(cases[0])
        ).whole_jaccard, 0.0)

    def test_no_source_tuple_rebuild_during_compiled_comparisons(self):
        a = compile_context_sets(prepared("Jag bilade till Europa."))
        b = compile_context_sets(prepared("Jag bilade upp golvet."))
        expected = compare_prepared_contexts(a.source, b.source)
        # Sentinel covers constructor names in the module; native
        # frozenset intersection may still create a temporary result.
        with patch("tokenizer_engine.context_sets.set",
                   side_effect=AssertionError("new set"), create=True), \
             patch("tokenizer_engine.context_sets.frozenset",
                   side_effect=AssertionError("new frozenset"), create=True):
            for _ in range(20):
                self.assertEqual(compare_compiled_contexts(a, b), expected)

    def test_type_checks_and_snapshot_identity(self):
        a = prepared("Jag bilade hem.")
        with self.assertRaises(TypeError):
            compile_context_sets(None)
        with self.assertRaises(TypeError):
            compare_compiled_contexts(a, a)
        changed = replace(a, document_sha256="fictional-replacement")
        self.assertEqual(compile_context_sets(changed).source.document_sha256,
                         "fictional-replacement")
        # No claim to authenticate a forged external snapshot.
        self.assertNotEqual(compile_context_sets(changed).source, a)

    def test_pair_symmetry_and_repeatability(self):
        a, b = (compile_context_sets(prepared(text)) for text in
                ("Åsa bilade till Europa.", "Åsa bilade upp källargolvet."))
        first = compare_compiled_contexts(a, b)
        self.assertEqual(first, compare_compiled_contexts(b, a))
        self.assertEqual(first, compare_prepared_contexts(a.source, b.source))
        for _ in range(100):
            self.assertEqual(first, compare_compiled_contexts(a, b))
        self.assertEqual(len(first.vector), 9)


if __name__ == "__main__":
    unittest.main()
