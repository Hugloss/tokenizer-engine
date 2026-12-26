"""Authored F1 fixtures. No MWE accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.mwe import MweIndex, longest_non_overlapping, mwe_annotations


def index():
    return MweIndex(["i dag", "till exempel", "å andra sidan",
                     "andra sidan", "på grund av"])


class MweTests(unittest.TestCase):
    def test_same_phrase_can_overlap_itself(self):
        hits = MweIndex(["ja ja"]).find("Ja ja ja")
        self.assertEqual([(h.start, h.end, h.surface) for h in hits],
                         [(0, 5, "Ja ja"), (3, 8, "ja ja")])

    def test_matches_exact_offsets_case_insensitive(self):
        text = "I dag, till exempel, regnar det."
        matches = index().find(text)
        self.assertEqual([m.surface for m in matches],
                         ["I dag", "till exempel"])
        for match in matches:
            self.assertEqual(text[match.start:match.end], match.surface)

    def test_overlaps_reported_as_layer(self):
        text = "Å andra sidan är det torrt."
        matches = index().find(text)
        self.assertEqual({m.phrase for m in matches},
                         {"å andra sidan", "andra sidan"})
        chosen = longest_non_overlapping(matches)
        self.assertEqual([m.phrase for m in chosen], ["å andra sidan"])

    def test_word_boundaries_respected(self):
        self.assertEqual(index().find("idagstill exempelvis"), ())

    def test_annotations_registered_kind(self):
        source = SourceText("På grund av regn.")
        (annotation,) = mwe_annotations(source, index())
        self.assertEqual(annotation.kind, "mwe")
        self.assertTrue(annotation.is_registered)
        self.assertEqual(annotation.label, "på grund av")

    def test_invalid_lexicon_rejected(self):
        with self.assertRaises(ValueError):
            MweIndex(["ensamt"])
        with self.assertRaises(ValueError):
            MweIndex([])


if __name__ == "__main__":
    unittest.main()
