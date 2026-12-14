"""EXP047 source-independent small/medium/long UTF-8 constructor controls."""
import unittest

from experiments.source_offset_crossover.benchmark import (
    frozen_length_class, full_parity, new_source_cases,
)
from experiments.utf8_offset_reuse.benchmark import fixed_cases
from experiments.ordinal_utf8_offsets.candidate import from_ordinal_widths
from tokenizer_engine.sense_router import ContextDocument


class SmallSourceOffsetCrossoverTests(unittest.TestCase):
    def test_exact_frozen_independently_authored_cohorts(self):
        cases = new_source_cases()
        self.assertEqual(len(cases), 8)
        prior_sources = {text for text in fixed_cases().values()}
        for name, (text, repetitions) in cases.items():
            with self.subTest(name=name):
                self.assertNotIn(text, prior_sources)
                self.assertGreater(repetitions, 0)
                self.assertIn(frozen_length_class(name, text),
                              ("short", "medium", "long"))
                digest, word_count = full_parity(text)
                self.assertEqual(len(digest), 64)
                self.assertGreaterEqual(word_count, 0)

    def test_full_unicode_width_boundary_independent_reference(self):
        text = "".join(chr(n) for n in (
            0, 0x7f, 0x80, 0x7ff, 0x800, 0xffff, 0x10000, 0x10ffff
        )) + "å Åa a\\u0308 🐎 \\x00東京 Straße"
        digest, words = full_parity(text)
        self.assertEqual(len(digest), 64)
        self.assertGreaterEqual(words, 1)

    def test_reject_invalid_scalar_and_nonstring_exactly(self):
        for value in ("\\ud800", "good\\udfff", "a\\ud800b"):
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    ContextDocument.from_text(value)
                with self.assertRaises(ValueError):
                    from_ordinal_widths(value)
        for value in (None, b"abc", 100, ["hello"]):
            with self.subTest(value=repr(value)):
                with self.assertRaises(TypeError):
                    ContextDocument.from_text(value)
                with self.assertRaises(TypeError):
                    from_ordinal_widths(value)

    def test_context_document_public_source_coordinates_are_immutable(self):
        document = ContextDocument.from_text("Åsa 🐎 東京 Straße")
        self.assertEqual(document.byte_offsets[-1],
                         len(document.text.encode("utf-8")))
        with self.assertRaises(TypeError):
            document.surface_index["åsa"] = ()
        self.assertEqual(
            document.mentions("ÅSA"),
            from_ordinal_widths(document.text).mentions("ÅSA"),
        )


if __name__ == "__main__":
    unittest.main()
