"""Gold-converter tests on fictional rows only. No publisher data."""
import csv
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import normalize
from gold_converter import convert_csv, convert_row

FIELDS = ["Lemgram", "Analysis", "Segmentation", "WordForm"]


def make_row(lemgram, analysis, segmentation, wordform):
    return {"Lemgram": lemgram, "Analysis": analysis,
            "Segmentation": segmentation, "WordForm": wordform}


class ConverterTest(unittest.TestCase):
    def test_compound_with_binding_and_initial_capital(self):
        converted, reason = convert_row(make_row(
            "Bokshus..nn.1", "r:bok, f:s, r:hus", "bok-s-hus", "compound"))
        self.assertIsNone(reason)
        self.assertEqual(converted["surface"], "Bokshus")
        self.assertEqual(converted["cohort"], "compound")
        self.assertTrue(converted["case_insensitive_alignment"])
        # Feeds normalize() directly: case-insensitive alignment,
        # binding attaches to the left piece, lexeme == form.
        row = normalize(converted)
        self.assertEqual(row["boundaries"], (4,))
        self.assertEqual(row["mechanisms"], ("s_link",))
        self.assertEqual(row["lexemes"], ("bok", "hus"))

    def test_cohorts_and_kind_mapping(self):
        simplex, _ = convert_row(make_row(
            "hus..nn.1", "r:hus", "hus", "root_lexeme"))
        self.assertEqual(simplex["cohort"], "simplex")
        derived, _ = convert_row(make_row(
            "förhuset..nn.1", "p:för, r:hus, i:et", "för-hus-et",
            "derivation"))
        self.assertEqual([s["kind"] for s in derived["segments"]],
                         ["prefix", "root", "suffix"])
        self.assertEqual(normalize(derived)["cohort"], "derivation")

    def test_exclusions_are_inventoried_not_repaired(self):
        cases = [
            (make_row("bok..nn.1", "r:bok", "bok", "unrecognized input"),
             "wordform_other"),
            (make_row("bok_hus..nn.1", "r:bok, r:hus", "bok-hus",
                      "compound"), "multiword"),
            (make_row("bok-hus..nn.1", "r:bok, r:hus", "bok-hus",
                      "compound"), "hyphenated"),
            (make_row("bokhus..nn.1", "", "", "compound"), "empty_analysis"),
            (make_row("bokhus..nn.1", "?:bok, r:hus", "bok-hus",
                      "compound"), "unknown_kind"),
            (make_row("bokhus..nn.1", "r:bok, r:hus", "bok-hus-x",
                      "compound"), "segmentation_mismatch"),
            (make_row("bok..nn.1", "r:bok", "bok", "compound"),
             "compound_lt_2_roots"),
            (make_row("bokhus..nn.1", "r:bok, r:hus", "bok-hus",
                      "lexicalized_form"), "wordform_lexicalized_form"),
            (make_row("bokhus", "r:bok, r:hus", "bok-hus", "compound"),
             "no_suffix"),
        ]
        for row, expected in cases:
            with self.subTest(expected=expected):
                converted, reason = convert_row(row)
                self.assertIsNone(converted)
                self.assertEqual(reason, expected)

    def test_convert_csv_round_trip(self):
        rows = [
            make_row("Bokshus..nn.1", "r:bok, f:s, r:hus", "bok-s-hus",
                     "compound"),
            make_row("hus..nn.1", "r:hus", "hus", "root_lexeme"),
            make_row("bok_hus..nn.1", "r:bok, r:hus", "bok-hus",
                     "compound"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            source, output, inventory = (os.path.join(tmp, name) for name in
                                         ("in.csv", "out.jsonl", "inv.json"))
            with open(source, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            counts = convert_csv(source, output, inventory)
            self.assertEqual(counts["input_rows"], 3)
            self.assertEqual(counts["converted"], 2)
            self.assertEqual(counts["excluded_multiword"], 1)
            with open(output, encoding="utf-8") as handle:
                converted = [json.loads(line) for line in handle]
            self.assertEqual(len(converted), 2)
            for row in converted:
                normalize(row)  # every converted row aligns
            with open(inventory, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["converted"], 2)


if __name__ == "__main__":
    unittest.main()
