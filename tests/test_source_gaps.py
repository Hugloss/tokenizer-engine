"""First-party authored exact-original-source whitespace controls for WSD019."""

import unittest

from tokenizer_engine.source_gaps import horizontal_word_gap


class SourceGapTests(unittest.TestCase):
    def test_horizontal_spaces_preserve_word_adjacency(self):
        for gap in (" ", "\t", "  \t ", "\u00a0", "\u2003", "\u3000", "\u2007\t\u00a0"):
            with self.subTest(gap=repr(gap)):
                self.assertTrue(horizontal_word_gap(gap))

    def test_ascii_vertical_separators_never_join_context(self):
        for gap in ("\n", "\r", "\r\n", "\v", "\f", "\x85"):
            with self.subTest(gap=repr(gap)):
                self.assertFalse(horizontal_word_gap(gap))

    def test_unicode_line_paragraph_separators_never_join_context(self):
        for gap in ("\u2028", "\u2029", " \u2028 ", "\u00a0\u2029\t"):
            with self.subTest(gap=repr(gap)):
                self.assertFalse(horizontal_word_gap(gap))

    def test_other_control_separators_are_not_horizontal(self):
        for gap in ("\x1c", "\x1d", "\x1e", "\x1f", "\t\x1c"):
            with self.subTest(gap=repr(gap)):
                self.assertFalse(horizontal_word_gap(gap))

    def test_punctuation_and_empty_slice_are_barriers(self):
        for gap in ("", ".", ",", "/", " - ", ";", "\u200b", "  ,  "):
            with self.subTest(gap=repr(gap)):
                self.assertFalse(horizontal_word_gap(gap))

    def test_invalid_nonstring_inputs_fail_closed(self):
        for gap in (None, b" ", True, [" "], 0):
            with self.subTest(gap=repr(gap)):
                with self.assertRaises(TypeError):
                    horizontal_word_gap(gap)

    def test_original_utf8_source_text_is_not_changed(self):
        original = "lager\u2028hjul \u00a0axel\t\u2003kullager"
        first = original.split("hjul")[0].removeprefix("lager")
        self.assertFalse(horizontal_word_gap(first))
        self.assertEqual(original.encode("utf-8").decode("utf-8"), original)
        self.assertTrue(horizontal_word_gap(" \u00a0"))


if __name__ == "__main__":
    unittest.main()
