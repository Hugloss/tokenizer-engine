"""Independent authored field/prose controls; no product originals."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.identifiers import find_identifiers, identifier_annotations, segment_preserving_identifiers


class NumericIdentifierFieldTests(unittest.TestCase):
    def test_explicit_context_recognizes_exact_fields(self):
        for value in ("0", "7", "000042", "83746192", "9" * 128):
            with self.subTest(length=len(value)):
                self.assertEqual(find_identifiers(value), ())
                span, = find_identifiers(value, numeric_identifier_field=True)
                self.assertEqual((span.start, span.end, span.surface, span.identifier_type),
                                 (0, len(value), value, "part_number"))
                self.assertEqual(span.search_key, value)
                part, = segment_preserving_identifiers(value, numeric_identifier_field=True)
                self.assertEqual(part.surface, value)
                self.assertTrue(part.is_identifier)
                annotation, = identifier_annotations(SourceText(value), numeric_identifier_field=True)
                self.assertEqual(annotation.provenance.origin, "caller_supplied")
                self.assertEqual(annotation.label, value)
                self.assertEqual((annotation.span.byte_start, annotation.span.byte_end), (0, len(value)))

    def test_non_numeric_context_and_ordinary_text_unchanged(self):
        negatives = ("", " 123", "123 ", "12 34", "12.34", "12,34", "2026-12-22",
                     "15:30", "123/456", "12-34", "٣٤", "１２３", "9" * 129,
                     "Qty 12", "2027", "42 kronor", "voltage 24 V",
                     "motor 24V", "AB123", "M12x1.5", "6205-2RS")
        for value in negatives:
            ordinary = find_identifiers(value)
            self.assertEqual(find_identifiers(value, numeric_identifier_field=False), ordinary)
            self.assertEqual("".join(p.surface for p in segment_preserving_identifiers(value)), value)
            if value != "2027":
                # Explicit field flag never manufactures a partial match.
                self.assertEqual(find_identifiers(value, numeric_identifier_field=True), ordinary)
        for value in ("2027", "42 kronor", "Qty 12", "voltage 24 V", "15:30", "12.34", "12,34"):
            self.assertEqual(find_identifiers(value), ())
        annotation, = identifier_annotations(SourceText("AB123"), numeric_identifier_field=True)
        self.assertEqual(annotation.provenance.origin, "heuristic")

    def test_type_check_explicit_context(self):
        for flag in (1, "true", None, [], object()):
            for fn in (find_identifiers, segment_preserving_identifiers):
                with self.assertRaises(TypeError):
                    fn("123", numeric_identifier_field=flag)
            with self.assertRaises(TypeError):
                identifier_annotations(SourceText("123"), numeric_identifier_field=flag)
