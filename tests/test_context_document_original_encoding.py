"""Independent original UTF-8 constructor oracle for default promotion.

The reference reproduces the original per-character UTF-8 encode-length
coordinate calculation. It NEVER calls the ordinal implementation or
the EXP040/EXP047 candidate. This catches correlated byte-width bugs.
"""
import hashlib
import random
from types import MappingProxyType
import unittest

from tokenizer_engine.sense_fusion import word_spans
from tokenizer_engine.sense_router import ContextDocument


def original_encoding_constructor(text):
    """Original, test-only exact source-document construction."""
    if type(text) is not str:
        raise TypeError("expected a plain string")
    try:
        raw = text.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode scalar") from exc
    offsets = [0]
    for char in text:
        offsets.append(offsets[-1] + len(char.encode("utf-8")))
    words = word_spans(text)
    by_surface = {}
    for span in words:
        by_surface.setdefault(span.surface.casefold(), []).append(span)
    return ContextDocument(
        text, hashlib.sha256(raw).hexdigest(), words, tuple(offsets),
        MappingProxyType({span.start: i for i, span in enumerate(words)}),
        MappingProxyType({key: tuple(value) for key, value in by_surface.items()}),
    )


def compare_all_public_source_fields(test, source):
    new = ContextDocument.from_text(source)
    old = original_encoding_constructor(source)
    test.assertEqual(type(new), type(old))
    test.assertEqual(new.text, old.text)
    test.assertEqual(new.sha256, old.sha256)
    test.assertEqual(new.words, old.words)
    test.assertEqual(new.byte_offsets, old.byte_offsets)
    test.assertEqual(dict(new.word_start_index), dict(old.word_start_index))
    test.assertEqual(dict(new.surface_index), dict(old.surface_index))
    test.assertEqual(len(new.byte_offsets), len(source) + 1)
    test.assertEqual(new.byte_offsets[-1], len(source.encode("utf-8")))
    for name in ("bilade", "åsa", "strasse", "東京", "русский", "a"):
        test.assertEqual(new.mentions(name), old.mentions(name))


class ContextDocumentOriginalEncodingTests(unittest.TestCase):
    def test_existing_frozen_source_cohorts_against_independent_oracle(self):
        # The old source algorithm itself is written above, independently.
        from experiments.source_offset_crossover.benchmark import new_source_cases
        for name, (source, _) in new_source_cases().items():
            with self.subTest(name=name):
                compare_all_public_source_fields(self, source)

    def test_exact_unicode_utf8_width_boundary_controls(self):
        spans = [
            chr(x) for x in (
                0, 0x7f, 0x80, 0x7ff, 0x800, 0xffff, 0x10000,
                0x10ffff,
            )
        ]
        for source in (
            "".join(spans),
            "jag bilade ner till Europa; jag bilade upp källargolvet.",
            "å Å ä Ä ö Ö Æ æ Straße STRASSE ı İ",
            "東京 🐎 🚀 русские слово",
            "a" + chr(0x0308) + " b" + chr(0x0301),
            "a" + chr(0) + "b" + chr(10) + "c",
            "🙂" * 255,
            "a" * 1025,
        ):
            with self.subTest(source_sha=hashlib.sha256(
                    source.encode("utf-8")).hexdigest()[:12]):
                compare_all_public_source_fields(self, source)

    def test_deterministically_varied_valid_unicode_does_not_change_offsets(self):
        generator = random.Random(470047)
        alphabet = (
            list("aAbB_90,. \\nÅåÄäÖößİ東京🐎🚀")
            + [chr(n) for n in (0, 0x7f, 0x80, 0x7ff,
                                0x800, 0xffff, 0x10000, 0x10ffff, 0x0308)]
        )
        for i in range(128):
            source = "".join(generator.choice(alphabet)
                             for _ in range(generator.randrange(0, 160)))
            with self.subTest(sample=i):
                compare_all_public_source_fields(self, source)

    def test_original_lone_surrogate_and_nonstr_inputs_still_fail(self):
        for text in (chr(0xd800), "x" + chr(0xdfff), chr(0xdbff) + "end"):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    original_encoding_constructor(text)
                with self.assertRaises(ValueError):
                    ContextDocument.from_text(text)
        for value in (None, b"abc", 14, [], {"x":"y"}):
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    original_encoding_constructor(value)
                with self.assertRaises(TypeError):
                    ContextDocument.from_text(value)

    def test_repeated_casefold_mentions_and_original_indices_are_immutable(self):
        source = "Åsa bilade till Europa, Åsa bilade upp källargolvet."
        new = ContextDocument.from_text(source)
        old = original_encoding_constructor(source)
        self.assertEqual(len(new.mentions("BILADE")), 2)
        self.assertEqual(new.mentions("ÅSA"), old.mentions("ÅSA"))
        self.assertEqual(new.word_start_index, old.word_start_index)
        self.assertEqual(new.surface_index, old.surface_index)
        with self.assertRaises(TypeError):
            new.word_start_index[0] = 123
        with self.assertRaises(TypeError):
            new.surface_index["bilade"] = ()

    def test_subclass_factory_retains_original_cls_construction(self):
        class DerivedDocument(ContextDocument):
            pass
        result = DerivedDocument.from_text("Åsa 🐎")
        self.assertIsInstance(result, DerivedDocument)
        self.assertEqual(result.byte_offsets, original_encoding_constructor("Åsa 🐎").byte_offsets)


if __name__ == "__main__":
    unittest.main()
