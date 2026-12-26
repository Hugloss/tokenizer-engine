"""Authored E7 fixtures. No technical-gold accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.identifiers import find_identifiers
from tokenizer_engine.stylized import find_stylized
from tokenizer_engine.technical_compounds import (
    find_technical_compounds, technical_annotations)


class TechnicalCompoundTests(unittest.TestCase):
    def test_adjacent_compounds_share_identifier_boundaries(self):
        text = "Å “M12x1,5-skruv”,CNC-fräs;6205-2RS-lager"
        compounds = find_technical_compounds(text)
        self.assertEqual([c.surface for c in compounds],
                         ["M12x1,5-skruv", "CNC-fräs", "6205-2RS-lager"])
        self.assertEqual([c.parts[0].surface for c in compounds],
                         ["M12x1,5", "CNC", "6205-2RS"])
        self.assertEqual([(i.start, i.end) for i in find_identifiers(text)],
                         [(c.start, c.end) for c in compounds
                          if c.parts[0].role == "identifier"])
        self.assertEqual(find_stylized(text), ())
        for compound in compounds:
            for part in compound.parts:
                self.assertEqual(text[part.start:part.end], part.surface)

    def test_short_identifier_and_dimension_prefixes(self):
        for prefix in ("M8", "AB123", "M12x1.5", "M12x1,5", "M12x1,5mm", "6205-2RS"):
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
