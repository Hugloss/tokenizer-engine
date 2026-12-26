"""Authored F3 fixtures. No real corpus text; no accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.sentences import find_sentences, sentence_annotations


def surfaces(text):
    return [s.surface for s in find_sentences(text)]


class SentenceBoundaryTests(unittest.TestCase):
    def test_windows_blank_line_and_swedish_opening_quote(self):
        self.assertEqual(surfaces("Först\r\n \r\nsedan"), ["Först", "sedan"])
        self.assertEqual(surfaces("Först. ”Sedan.”"), ["Först.", "”Sedan.”"])

    def test_plain_sentences_split(self):
        self.assertEqual(
            surfaces("Företaget reparerar fordon. Verkstaden ligger i "
                     "Göteborg! Är den öppen?"),
            ["Företaget reparerar fordon.",
             "Verkstaden ligger i Göteborg!",
             "Är den öppen?"])

    def test_abbreviations_do_not_split(self):
        self.assertEqual(
            surfaces("Vi säljer t.ex. pumpar, ventiler m.m. till "
                     "industrin, bl.a. i Sverige. Nästa leverans "
                     "kommer ca. kl. 12.30."),
            ["Vi säljer t.ex. pumpar, ventiler m.m. till industrin, "
             "bl.a. i Sverige.",
             "Nästa leverans kommer ca. kl. 12.30."])

    def test_initials_decimals_and_identifiers_do_not_split(self):
        self.assertEqual(
            surfaces("A. B. Svensson beställde skruv M12x1.5 för 45.50 "
                     "kronor. Se www.exempel.se för detaljer."),
            ["A. B. Svensson beställde skruv M12x1.5 för 45.50 kronor.",
             "Se www.exempel.se för detaljer."])

    def test_ellipsis_and_mixed_runs(self):
        self.assertEqual(
            surfaces("Han tvekade... sedan gick han. Verkligen?! Ja."),
            ["Han tvekade... sedan gick han.", "Verkligen?!", "Ja."])

    def test_closing_quote_stays_with_sentence(self):
        self.assertEqual(
            surfaces("Hon sa: ”Vi kommer i morgon.” Sedan gick hon."),
            ["Hon sa: ”Vi kommer i morgon.”", "Sedan gick hon."])

    def test_no_split_default_for_short_record(self):
        text = "Reparation och underhåll av motorfordon"
        self.assertEqual(surfaces(text), [text])
        self.assertEqual(find_sentences(text)[0].terminator, "")

    def test_blank_line_is_boundary_single_newline_is_not(self):
        self.assertEqual(
            surfaces("Första stycket utan punkt\n\nAndra stycket. "
                     "Tredje meningen\nfortsätter här."),
            ["Första stycket utan punkt", "Andra stycket.",
             "Tredje meningen\nfortsätter här."])

    def test_offsets_exact_and_gaps_are_whitespace(self):
        text = "  Åäö är bokstäver.  Snöväg och fordonsreparation!  "
        spans = find_sentences(text)
        self.assertEqual([s.surface for s in spans],
                         ["Åäö är bokstäver.",
                          "Snöväg och fordonsreparation!"])
        for span in spans:
            self.assertEqual(text[span.start:span.end], span.surface)
        gap = text[spans[0].end:spans[1].start]
        self.assertTrue(gap.isspace() and gap)
        self.assertEqual([s.terminator for s in spans], [".", "!"])

    def test_empty_and_whitespace_only(self):
        self.assertEqual(find_sentences(""), ())
        self.assertEqual(find_sentences("  \n\n "), ())

    def test_contract_annotations(self):
        source = SourceText("En mening. Två meningar!")
        annotations = sentence_annotations(source)
        self.assertEqual([a.kind for a in annotations],
                         ["sentence", "sentence"])
        self.assertEqual(
            [a.span.surface(source) for a in annotations],
            ["En mening.", "Två meningar!"])
        # Byte offsets must slice the same surface in UTF-8.
        encoded = source.text.encode("utf-8")
        for annotation in annotations:
            span = annotation.span
            self.assertEqual(
                encoded[span.byte_start:span.byte_end].decode("utf-8"),
                span.surface(source))


if __name__ == "__main__":
    unittest.main()
