"""Regression controls for the WORD010 authored development scorer."""
import json
from pathlib import Path
import unittest

from word010_score import score


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(Path(__file__).with_name(
            "word010_contrasts.json").read_text(encoding="utf-8"))["cases"]
        self.fields = ("predicates", "head", "insufficient_family_evidence")
        self.oracle = {c["id"]: {f: c[f] for f in self.fields if f in c}
                       for c in self.cases}

    def test_oracle(self):
        result = score(self.cases, self.oracle)
        self.assertEqual(result["failures"], [])
        self.assertEqual(result["metrics"], {
            "predicates": {"correct": 7, "total": 7},
            "head": {"correct": 4, "total": 4},
            "insufficient_family_evidence": {"correct": 1, "total": 1}})

    def test_empty_evidence(self):
        result = score(self.cases, {c["id"]: {} for c in self.cases})
        self.assertEqual(len(result["failures"]), 12)
        self.assertTrue(all(v["correct"] == 0 for v in result["metrics"].values()))

    def test_family_flag_requires_boolean(self):
        field = "insufficient_family_evidence"
        for expected in (True, False):
            case = {"id": "u", field: expected}
            for value in (expected, not expected, int(expected), float(expected), None):
                with self.subTest(expected=expected, value=value):
                    result = score([case], {"u": {field: value}})
                    self.assertEqual(result["metrics"][field]["correct"],
                                     int(value is expected))

    def test_wrong_polarity(self):
        self.oracle["n1"] = {"predicates": [
            ["måla", None, "affirmed"], ["sälja", "färg", "affirmed"]]}
        self.assertEqual(score(self.cases, self.oracle)["failures"],
                         [{"id": "n1", "field": "predicates"}])

    def test_wrong_head(self):
        self.oracle["h1"] = {"head": "drivaxel"}
        self.assertEqual(score(self.cases, self.oracle)["failures"],
                         [{"id": "h1", "field": "head"}])

    def test_missing_id(self):
        del self.oracle["a1"]
        with self.assertRaises(ValueError):
            score(self.cases, self.oracle)

    def test_extra_id(self):
        self.oracle["extra"] = {}
        with self.assertRaises(ValueError):
            score(self.cases, self.oracle)

    def test_duplicate_case(self):
        with self.assertRaises(ValueError):
            score(self.cases + [self.cases[0]], self.oracle)


if __name__ == "__main__":
    unittest.main()
