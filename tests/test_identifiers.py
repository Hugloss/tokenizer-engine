"""Authored E6 fixtures. No real catalogue text; no recall claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.identifiers import (
    find_identifiers, identifier_annotations,
    segment_preserving_identifiers)


def surfaces(text):
    return [(s.surface, s.identifier_type) for s in find_identifiers(text)]


class IdentifierRecognitionTests(unittest.TestCase):
    def test_dimension_with_unit_keeps_its_last_decimal(self):
        self.assertEqual(surfaces("1,5×2,5mm,24V M12x1,5mm 1,5x2,5x3,5cm"), [
            ("1,5×2,5mm", "dimension"), ("24V", "dimension"),
            ("M12x1,5mm", "dimension"), ("1,5x2,5x3,5cm", "dimension")])

    def test_dimension_comma_is_local_to_its_part(self):
        text = "Å M12x1,5,24V 1,2×3,4,6205-2RS DIN-M12x1,5-skruv"
        expected = ["M12x1,5", "24V", "1,2×3,4", "6205-2RS", "DIN-M12x1,5-skruv"]
        segments = segment_preserving_identifiers(text)
        self.assertEqual([s.surface for s in segments if s.is_identifier], expected)
        self.assertEqual("".join(s.surface for s in segments), text)
        source = SourceText(text)
        annotations = identifier_annotations(source)
        self.assertEqual([a.span.surface(source) for a in annotations], expected)
        for a in annotations:
            self.assertEqual(text.encode()[a.span.byte_start:a.span.byte_end],
                             a.label.encode())

    def test_decimal_comma_dimensions_and_separate_codes(self):
        text = "M12x1,5 1,5mm 1,2×3,4 AB123,3M 42,75"
        self.assertEqual(surfaces(text), [
            ("M12x1,5", "dimension"), ("1,5mm", "dimension"),
            ("1,2×3,4", "dimension"), ("AB123", "alphanumeric_code"),
            ("3M", "alphanumeric_code")])
        self.assertEqual("".join(s.surface for s in segment_preserving_identifiers(text)), text)

    def test_part_numbers_stay_whole(self):
        self.assertEqual(
            surfaces("Kullager 6205-2RS och SKF-6205-2RS i lager."),
            [("6205-2RS", "part_number"),
             ("SKF-6205-2RS", "part_number")])

    def test_dimensions_and_codes(self):
        self.assertEqual(
            surfaces("Skruv M12x1.5, mutter M8, motor 24V 50Hz, "
                     "plåt 100x50, kod AB123 och 3M tejp."),
            [("M12x1.5", "dimension"), ("M8", "alphanumeric_code"),
             ("24V", "dimension"), ("50Hz", "dimension"),
             ("100x50", "dimension"), ("AB123", "alphanumeric_code"),
             ("3M", "alphanumeric_code")])

    def test_ordinary_swedish_prose_has_no_identifiers(self):
        text = ("Den 22 december 2026 klockan 12.30 köpte vi 3 äpplen "
                "för 45,50 kronor till CNC-fräsmaskinen i verkstaden.")
        self.assertEqual(find_identifiers(text), ())

    def test_dates_decimals_and_pure_numbers_excluded(self):
        self.assertEqual(
            surfaces("2026-12-22 12.30 1.5 1000 42"), [])

    def test_offsets_and_search_key_preserve_surface(self):
        text = "åäö 6205-2RS slut"
        (span,) = find_identifiers(text)
        self.assertEqual(text[span.start:span.end], "6205-2RS")
        self.assertEqual(span.search_key, "62052RS")
        self.assertEqual(span.surface, "6205-2RS")  # identity unchanged

    def test_partition_round_trip_exact(self):
        text = "Byt 6205-2RS (M12x1.5) mot SKF-6205-2RS!"
        segments = segment_preserving_identifiers(text)
        self.assertEqual("".join(s.surface for s in segments), text)
        self.assertEqual(
            [s.surface for s in segments if s.is_identifier],
            ["6205-2RS", "M12x1.5", "SKF-6205-2RS"])
        cursor = 0
        for segment in segments:
            self.assertEqual(segment.start, cursor)
            cursor = segment.end
        self.assertEqual(cursor, len(text))

    def test_empty_and_identifier_free_partition(self):
        self.assertEqual(segment_preserving_identifiers(""), ())
        segments = segment_preserving_identifiers("bara text")
        self.assertEqual(len(segments), 1)
        self.assertFalse(segments[0].is_identifier)

    def test_contract_annotations(self):
        source = SourceText("å 6205-2RS", language="sv")
        (annotation,) = identifier_annotations(source)
        self.assertEqual(annotation.kind, "identifier")
        self.assertEqual(annotation.provenance.origin, "heuristic")
        self.assertEqual(annotation.label, "6205-2RS")
        self.assertEqual(annotation.attributes,
                         (("identifier.type", "part_number"),))
        self.assertEqual(annotation.span.start, 2)
        # å is two UTF-8 bytes, plus one space.
        self.assertEqual(annotation.span.byte_start, 3)
        self.assertEqual(
            source.text[annotation.span.start:annotation.span.end],
            "6205-2RS")


if __name__ == "__main__":
    unittest.main()
