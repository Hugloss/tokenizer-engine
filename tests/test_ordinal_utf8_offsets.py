"""EXP039 exact source parity for source-only ordinal-width construction."""
import unittest

from experiments.ordinal_utf8_offsets.candidate import from_ordinal_widths
from experiments.utf8_offset_reuse.benchmark import fixed_cases, source_record
from tokenizer_engine.sense_router import ContextDocument


def assert_full_parity(test, text):
    original = ContextDocument.from_text(text)
    candidate = from_ordinal_widths(text)
    test.assertEqual(source_record(original), source_record(candidate))
    test.assertEqual(original, candidate)
    test.assertEqual(candidate.text, text)
    test.assertEqual(len(candidate.byte_offsets), len(text) + 1)
    offset = 0
    for i, char in enumerate(text):
        test.assertEqual(candidate.byte_offsets[i], offset)
        offset += len(char.encode("utf-8", errors="strict"))
    test.assertEqual(candidate.byte_offsets[-1], offset)
    for surface in ("bilade", "åsa", "strasse", "猫犬", "α", "東京"):
        test.assertEqual(original.mentions(surface), candidate.mentions(surface))


class OrdinalWidthConstructionTests(unittest.TestCase):
    def test_exp038_four_original_source_cohorts(self):
        for name, text in fixed_cases().items():
            with self.subTest(name=name):
                assert_full_parity(self, text)

    def test_every_byte_width_transition_and_unicode_controls(self):
        text = (
            chr(0) + chr(0x7f) + chr(0x80) + chr(0x7ff) +
            chr(0x800) + chr(0xffff) + chr(0x10000) + chr(0x10ffff) +
            "Åsa bilade till Europa, Straße STRASSE \\x00東京 🐎 a\\u0308 e\\u0301"
        )
        assert_full_parity(self, text)

    def test_empty_and_unusual_wordless_texts(self):
        for text in ("", "  ", "\\x00🐎", "🧬", "----", "\\x00", "foo  foo"):
            with self.subTest(text=text):
                assert_full_parity(self, text)

    def test_invalid_unicode_scalar_and_input_types(self):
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


if __name__ == "__main__":
    unittest.main()
