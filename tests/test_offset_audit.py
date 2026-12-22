"""A8 offset audit: codepoint vs UTF-8 byte vs grapheme, per emitter.

Property: for every span an emitter produces, slicing the source by
codepoint offsets yields the surface, and slicing the UTF-8 encoding
by byte offsets yields the same surface encoded. Grapheme clusters are
not an offset unit anywhere; where an emitter can split one, that is
pinned here as a documented limit, not silently relied on.
"""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.contract import SourceText, Span
from tokenizer_engine.identifiers import identifier_annotations
from tokenizer_engine.sense_fusion import word_spans

TRICKY = [
    "åäö",                # 3 codepoints, 6 bytes
    "e\u0301lan",          # combining acute: 5 codepoints, 6 bytes
    "\U0001F1F8\U0001F1EA flagga",   # regional indicators: 9 cp, 15 bytes
    "\U0001F469\u200d\U0001F4BB kod",  # ZWJ sequence: 7 cp, 15 bytes
    "skogsväg",
]


class OffsetAuditTests(unittest.TestCase):
    def assert_span_consistent(self, text, start, end, byte_start, byte_end):
        surface = text[start:end]
        self.assertEqual(text.encode("utf-8")[byte_start:byte_end],
                         surface.encode("utf-8"))
        self.assertEqual(byte_start, len(text[:start].encode("utf-8")))
        self.assertEqual(byte_end, len(text[:end].encode("utf-8")))

    def test_contract_span_offsets(self):
        for text in TRICKY:
            source = SourceText(text)
            self.assertEqual(source.codepoint_length, len(text))
            self.assertEqual(source.byte_length, len(text.encode("utf-8")))
            for start in range(len(text) + 1):
                span = Span.of(source, start, len(text))
                self.assert_span_consistent(
                    text, span.start, span.end, span.byte_start, span.byte_end)

    def test_word_spans_are_codepoint_offsets(self):
        for text in TRICKY:
            for span in word_spans(text):
                self.assertEqual(text[span.start:span.end], span.surface)

    def test_combining_mark_splits_word_span_documented_limit(self):
        # \w excludes combining marks: e + U+0301 is one grapheme but
        # two word-span pieces. Consumers needing graphemes must not
        # treat word_spans boundaries as grapheme boundaries.
        spans = word_spans("e\u0301lan")
        self.assertEqual([(s.start, s.end) for s in spans], [(0, 1), (2, 5)])

    def test_compound_pieces_and_contract_annotations(self):
        tokenizer = CompoundTokenizer({"skog": 5.0, "väg": 5.0})
        source, decision = tokenizer.decide_contract("skogsväg")
        self.assertEqual(decision.status, "accepted")
        for annotation in decision.safe.annotations:
            span = annotation.span
            self.assert_span_consistent(
                source.text, span.start, span.end,
                span.byte_start, span.byte_end)
        analysis = tokenizer.analyze("skogsväg")[0]
        self.assertTrue(analysis.verify_round_trip())
        for piece in analysis.pieces:
            self.assert_span_consistent(
                "skogsväg", piece.start, piece.end,
                piece.byte_start, piece.byte_end)

    def test_identifier_annotation_offsets(self):
        text = "åäö 6205-2RS \U0001F600 M12x1.5"
        source = SourceText(text)
        annotations = identifier_annotations(source)
        self.assertEqual([a.label for a in annotations],
                         ["6205-2RS", "M12x1.5"])
        for annotation in annotations:
            span = annotation.span
            self.assertEqual(text[span.start:span.end], annotation.label)
            self.assert_span_consistent(
                text, span.start, span.end, span.byte_start, span.byte_end)


if __name__ == "__main__":
    unittest.main()
