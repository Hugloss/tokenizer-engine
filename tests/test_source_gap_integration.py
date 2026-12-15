"""WSD019 native integration controls; authored examples, not model accuracy."""

import unittest

from tokenizer_engine.contextual_cues import _same_line_gap as cue_gap
from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
from tokenizer_engine.phrase_expansion import _same_line_gap as phrase_gap
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.source_gaps import horizontal_word_gap


class SourceGapIntegrationTests(unittest.TestCase):
    def test_exact_after_anchor_never_reads_across_vertical_source_separator(self):
        index = ContextFrameIndex((ContextFrame(
            "WSD019:after", "bearing", "lager", "reviewed", "first_party",
            after=("hjul",),
        ),))
        for gap in ("\u0085", "\u2028", "\u2029", "\n", "\v", "\f", "\x1c"):
            with self.subTest(gap=repr(gap)):
                document = ContextDocument.from_text("lager" + gap + "hjul")
                mention, = document.mentions("lager")
                self.assertEqual(index.match(document, mention).reason, "no_match")

    def test_window_cues_stop_at_vertical_source_separator(self):
        index = ContextFrameIndex((ContextFrame(
            "WSD019:window", "bearing", "lager", "reviewed", "first_party",
            cue_after_any=("hjul",), cue_window=2,
        ),))
        for gap in ("\u0085", "\u2028", "\u2029", "\r\n", "\x1f", " / "):
            with self.subTest(gap=repr(gap)):
                document = ContextDocument.from_text("lager" + gap + "hjul")
                mention, = document.mentions("lager")
                self.assertEqual(index.match(document, mention).reason, "no_match")

    def test_horizontal_spaces_keep_previous_context_matching(self):
        index = ContextFrameIndex((ContextFrame(
            "WSD019:horizontal", "bearing", "lager", "reviewed", "first_party",
            after=("hjul",),
        ),))
        for gap in (" ", "\t", " \u00a0", "\u2003"):
            with self.subTest(gap=repr(gap)):
                document = ContextDocument.from_text("lager" + gap + "hjul")
                mention, = document.mentions("lager")
                self.assertEqual(index.match(document, mention).reason, "matched")
                self.assertEqual(document.text[mention.start:mention.end], "lager")
                self.assertEqual(document.byte_offsets[-1], len(document.text.encode("utf-8")))

    def test_phrase_and_context_cues_share_exact_source_gap_contract(self):
        for gap in (" ", "\t", "\u00a0", "\u2003", "\u0085", "\u2028",
                    "\u2029", "\n", "\r\n", "\v", "\f", "\x1c", " / ", ""):
            with self.subTest(gap=repr(gap)):
                text = "lager" + gap + "hjul"
                expected = horizontal_word_gap(gap)
                self.assertEqual(cue_gap(gap), expected)
                self.assertEqual(phrase_gap(text, len("lager"), len("lager") + len(gap)),
                                 expected)


if __name__ == "__main__":
    unittest.main()
