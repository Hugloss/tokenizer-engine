"""Authored E8 fixtures. Flagging only; no accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.stylized import find_stylized, stylized_annotations


class StylizedTests(unittest.TestCase):
    def test_punctuation_separates_evidence_from_identifiers_and_addresses(self):
        source = SourceText("Å “h4llå”,24V;info@example.com,sk0gen:3\0h@llå")
        annotations = stylized_annotations(source)
        self.assertEqual(
            [(a.span.surface(source), a.label) for a in annotations],
            [("h4llå", "hallå"), ("sk0gen", "skogen"), ("h@llå", "hallå")])
        self.assertEqual(annotations[1].attribute("substitutions"), "0>o")

    def test_substitutions_need_letter_contact_and_exclude_email_and_units(self):
        self.assertEqual(find_stylized("ord:3 info@example.com 5mm 1kg"), ())
        self.assertEqual(find_stylized("h@llå")[0].candidate_reading, "hallå")

    def test_flags_stylized_tokens_with_candidate_reading(self):
        spans = find_stylized("W3xthuset och h4llå i sk0gen")
        self.assertEqual([s.surface for s in spans],
                         ["W3xthuset", "h4llå", "sk0gen"])
        self.assertEqual(spans[0].candidate_reading, "Wexthuset")
        self.assertEqual(spans[1].candidate_reading, "hallå")

    def test_original_preserved_offsets_exact(self):
        text = "åäö W3xthuset!"
        (span,) = find_stylized(text)
        self.assertEqual(text[span.start:span.end], "W3xthuset")

    def test_identifiers_and_numbers_never_flagged(self):
        self.assertEqual(find_stylized("6205-2RS M12x1.5 24V 2026-12-23"), ())

    def test_ordinary_swedish_never_flagged(self):
        self.assertEqual(
            find_stylized("Skogsvägen är lång, t.ex. 3 km."), ())

    def test_contract_annotations_flagged_unregistered(self):
        source = SourceText("W3xthuset")
        (annotation,) = stylized_annotations(source)
        self.assertEqual(annotation.kind, "stylized")
        self.assertFalse(annotation.is_registered)
        self.assertEqual(annotation.label, "Wexthuset")
        self.assertEqual(source.text[annotation.span.start:annotation.span.end],
                         "W3xthuset")


if __name__ == "__main__":
    unittest.main()
