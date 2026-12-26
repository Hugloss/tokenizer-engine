"""Authored F5 fixtures. No split-accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.segmentation import (
    candidate_boundaries, segment, segment_annotations)

LONG = ("Företaget tillverkar komponenter för fordonsindustrin. "
        "Produktionen sker i Sverige med fokus på kvalitet. "
        "Kunderna finns främst i Europa och Nordamerika.\n\n"
        "Bolaget grundades 1998 och har vuxit stadigt sedan dess. "
        "I dag sysselsätter verksamheten omkring 240 personer. "
        "Huvudkontoret ligger i anslutning till fabriken.")


class SegmentationTests(unittest.TestCase):
    def test_short_records_validate_the_same_inputs_as_long_records(self):
        for text in ("", "kort", LONG):
            for options in ({"min_chars": False}, {"min_chars": -1},
                            {"min_strength": float("nan")}, {"min_strength": 1.1}):
                with self.subTest(length=len(text), options=options):
                    with self.assertRaises(ValueError):
                        segment(text, **options)
                    with self.assertRaises(ValueError):
                        segment_annotations(SourceText(text), **options)
        with self.assertRaises(TypeError):
            segment(b"kort")

    def test_whitespace_breaks_keep_strongest_evidence(self):
        for gap in ("\n \t\n", "\r\n\r\n"):
            text = "ett" + gap + "två"
            (boundary,) = candidate_boundaries(text)
            self.assertEqual((boundary.kind, boundary.offset), ("paragraph", 3))
            self.assertEqual(segment(text, min_chars=0).round_trip(), text)
        self.assertEqual(candidate_boundaries("Först.\nSedan.")[0].kind, "sentence")
        source = SourceText("ett\ntvå")
        self.assertEqual(candidate_boundaries(source.text)[0].kind, "line")
        self.assertEqual(len(segment_annotations(source, min_chars=0)), 1)
        self.assertEqual(len(segment_annotations(source, min_chars=0, min_strength=0.6)), 2)

    def test_short_record_defaults_to_no_split(self):
        text = "Vi tillverkar skruvar. Kontakta oss för offert."
        result = segment(text)
        self.assertEqual(result.segments, ((0, len(text)),))
        self.assertEqual(result.round_trip(), text)

    def test_long_record_splits_and_round_trips(self):
        result = segment(LONG)
        self.assertGreater(len(result.segments), 1)
        self.assertEqual(result.round_trip(), LONG)

    def test_paragraph_boundary_strongest(self):
        kinds = {b.kind for b in candidate_boundaries(LONG)}
        self.assertIn("paragraph", kinds)
        strengths = [b.strength for b in candidate_boundaries(LONG)]
        self.assertTrue(all(0.0 <= s <= 1.0 for s in strengths))

    def test_opt_out_of_no_split(self):
        text = "En mening. En till."
        result = segment(text, min_chars=0)
        self.assertEqual(len(result.segments), 2)
        self.assertEqual(result.round_trip(), text)

    def test_empty_and_single(self):
        self.assertEqual(segment("").segments, ())
        self.assertEqual(segment("Bara en mening.").segments, ((0, 15),))

    def test_annotations_partition_exactly(self):
        source = SourceText(LONG)
        annotations = segment_annotations(source)
        covered = "".join(
            LONG[a.span.start:a.span.end] for a in annotations)
        self.assertEqual(covered, LONG)


if __name__ == "__main__":
    unittest.main()
