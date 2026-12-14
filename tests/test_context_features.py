"""WSD006 authored context-feature parity, symmetry and source isolation."""
from dataclasses import FrozenInstanceError, replace
from itertools import product
import math
import unittest

from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.context_features import (
    PreparedMentionContext, ContextPairFeatures,
    prepare_mention_context, compare_prepared_contexts,
)


def prepared(text, focus):
    doc = ContextDocument.from_text(text)
    pos = text.index(focus)
    return prepare_mention_context(doc, TextSpan(pos, pos+len(focus), focus))


def independent_features(a, b):
    """Separate elementary set/Jaccard oracle for 256+ fictional pairs."""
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


class ContextFeatureContracts(unittest.TestCase):
    def test_swedish_minimal_pair_and_original_bytes(self):
        travel = prepared("Åsa bilade till Europa 🐎.", "bilade")
        demolition = prepared("Åsa bilade upp källargolvet.", "bilade")
        self.assertEqual(travel.word, "bilade")
        self.assertEqual(travel.byte_start, len("Åsa ".encode("utf-8")))
        self.assertEqual(travel.byte_end, len("Åsa bilade".encode("utf-8")))
        self.assertNotIn("bilade", travel.full_tokens)
        self.assertEqual(travel.right_neighbor, "till")
        self.assertEqual(demolition.right_neighbor, "upp")
        actual = compare_prepared_contexts(travel, demolition)
        self.assertIsInstance(actual, ContextPairFeatures)
        self.assertEqual(actual.vector, independent_features(travel, demolition))
        self.assertEqual(len(actual.vector), 9)
        self.assertEqual(actual.focus_form_same, 1.0)

    def test_synthetic_pair_symmetry_and_exhaustive_reference(self):
        words = ("träd", "hus", "snö", "väg", "golv", "🐎", "bok", "stål")
        sentences = []
        for left, right in product(words, repeat=2):
            sentence = f"{left} bilade till {right}."
            sentences.append(prepared(sentence, "bilade"))
        checks = 0
        for i in range(0, 64):
            for j in range(0, 64, 13):
                a, b = sentences[i], sentences[j]
                original = compare_prepared_contexts(a, b).vector
                backwards = compare_prepared_contexts(b, a).vector
                self.assertEqual(original, backwards)
                self.assertEqual(original, independent_features(a, b))
                self.assertTrue(all(math.isfinite(x) and 0 <= x <= 1 for x in original))
                checks += 1
        self.assertGreaterEqual(checks, 256)

    def test_non_router_compatible_multiword_and_symbols(self):
        text = "Det gamla källar-golvet blev bilat upp."
        start = text.index("källar-golvet")
        surface = "källar-golvet"
        doc = ContextDocument.from_text(text)
        source = prepare_mention_context(
            doc, TextSpan(start, start+len(surface), surface))
        self.assertEqual(source.word, surface)
        self.assertEqual(source.byte_start, len(text[:start].encode("utf-8")))
        self.assertNotIn("källar", source.full_tokens)
        self.assertNotIn("golvet", source.full_tokens)
        self.assertEqual(source.right_neighbor, "blev")

    def test_nul_emoji_unicode_and_absent_neighbors(self):
        a = prepared("🐎\x00bilade", "bilade")
        b = prepared("bilade\x00🐎", "bilade")
        self.assertEqual(a.byte_end, len("🐎\x00bilade".encode("utf-8")))
        self.assertEqual(b.byte_start, 0)
        self.assertEqual(a.right_neighbor, None)
        self.assertEqual(b.left_neighbor, None)
        self.assertTrue(all(math.isfinite(x) for x in
                            compare_prepared_contexts(a, b).vector))

    def test_invalid_span_and_type_rejected(self):
        doc = ContextDocument.from_text("Jag bilade till Europa.")
        for invalid in (
            TextSpan(4, 10, "wrong"),
            TextSpan(-1, 3, "Jag"),
            TextSpan(4, 4, ""),
            TextSpan(4, 100, "bilade"),
            TextSpan(True, 10, "bilade"),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                prepare_mention_context(doc, invalid)
        with self.assertRaises(TypeError):
            prepare_mention_context(object(), TextSpan(4, 10, "bilade"))
        with self.assertRaises(TypeError):
            compare_prepared_contexts(object(), object())

    def test_immutable_reuse_and_explicit_features(self):
        ctx = prepared("Jag bilade hela dagen.", "bilade")
        copy = ctx
        before = compare_prepared_contexts(ctx, copy)
        for _ in range(10):
            self.assertEqual(compare_prepared_contexts(ctx, copy), before)
        self.assertEqual(before.vector[:2], (1., 1.))
        with self.assertRaises(FrozenInstanceError):
            ctx.word = "changed"
        with self.assertRaises(FrozenInstanceError):
            before.whole_jaccard = -1
        forged = replace(ctx, document_sha256="changed")
        self.assertNotEqual(forged.document_sha256, ctx.document_sha256)


if __name__ == "__main__":
    unittest.main()
