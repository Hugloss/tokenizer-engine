"""Authored E7 fixtures. No technical-gold accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.technical_compounds import (
    find_technical_compounds, technical_annotations)


class TechnicalCompoundTests(unittest.TestCase):
    def test_short_identifier_and_dimension_prefixes(self):
        for prefix in ("M8", "AB123", "M12x1.5", "M12x1,5", "6205-2RS"):
            (compound,) = find_technical_compounds(f"Å {prefix}-skruv.")
            self.assertEqual([(p.surface, p.role) for p in compound.parts],
                             [(prefix, "identifier"), ("skruv", "word")])

    def test_abbreviation_prefix_preserved(self):
        (compound,) = find_technical_compounds("En CNC-fräsmaskin säljes.")
        self.assertEqual(compound.surface, "CNC-fräsmaskin")
        self.assertEqual([(p.surface, p.role) for p in compound.parts],
                         [("CNC", "abbreviation"), ("fräsmaskin", "word")])

    def test_identifier_never_split_internally(self):
        compounds = find_technical_compounds("6205-2RS-lager i lager")
        self.assertEqual(len(compounds), 1)
        surfaces = [p.surface for p in compounds[0].parts]
        self.assertIn("6205-2RS", surfaces)
        self.assertIn("lager", surfaces)

    def test_ordinary_hyphenated_word_not_technical(self):
        self.assertEqual(find_technical_compounds("en väl-känd metod"), ())

    def test_offsets_exact(self):
        text = "Åter SKF-lager."
        (compound,) = find_technical_compounds(text)
        self.assertEqual(text[compound.start:compound.end], "SKF-lager")
        for part in compound.parts:
            self.assertEqual(text[part.start:part.end], part.surface)

    def test_annotations(self):
        annotations = technical_annotations(SourceText("CNC-fräsmaskin"))
        self.assertEqual([a.label for a in annotations],
                         ["CNC", "fräsmaskin"])
        self.assertTrue(all(a.kind == "compound.piece"
                            for a in annotations))


if __name__ == "__main__":
    unittest.main()
