"""Authored D7 fixtures. No per-occurrence accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.occurrences import (
    find_occurrences, occurrence_annotations)

TEXT = ("Han satte sig på banken vid ån. "
        "Sedan gick han till banken för att låna pengar.")


class OccurrenceTests(unittest.TestCase):
    def test_phrase_occurrences_are_overlapping_and_sentence_local(self):
        mentions = find_occurrences("Ja ja ja", "ja ja")
        self.assertEqual([(m.start, m.end) for m in mentions], [(0, 5), (3, 8)])
        self.assertEqual(find_occurrences("Ja. Nej.", "Ja. Nej"), ())

    def test_each_occurrence_independent_span_and_context(self):
        occurrences = find_occurrences(TEXT, "banken")
        self.assertEqual(len(occurrences), 2)
        self.assertEqual([o.index for o in occurrences], [0, 1])
        self.assertNotEqual(occurrences[0].start, occurrences[1].start)
        self.assertIn("ån", occurrences[0].context(TEXT))
        self.assertIn("låna", occurrences[1].context(TEXT))
        for occurrence in occurrences:
            self.assertEqual(
                TEXT[occurrence.start:occurrence.end], "banken")

    def test_case_insensitive_and_boundaries(self):
        self.assertEqual(len(find_occurrences("Banken. banken!", "banken")), 2)
        self.assertEqual(find_occurrences("bankerna", "banken"), ())

    def test_annotations_registered_kind(self):
        annotations = occurrence_annotations(SourceText(TEXT), "banken")
        self.assertEqual(len(annotations), 2)
        self.assertTrue(all(a.kind == "sense.mention" and a.is_registered
                            for a in annotations))

    def test_invalid_surface_rejected(self):
        with self.assertRaises(ValueError):
            find_occurrences(TEXT, "  ")


if __name__ == "__main__":
    unittest.main()
