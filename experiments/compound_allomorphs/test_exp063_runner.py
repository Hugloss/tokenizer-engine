"""Mock-row tests for the EXP063 runner. No gold data involved."""
import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import (assert_no_leakage, build_lexicon, feasibility,
                           normalize, run, split_of)


def mock_rows(n=400):
    firsts = ["skol", "bok", "hus", "väg", "barn", "gård", "tid", "rum",
              "sol", "vind", "berg", "sjö", "skog", "stad", "land", "hav"]
    seconds = ["plats", "gång", "dörr", "fönster", "trappa", "kök",
               "hall", "gata", "bro", "torg", "park", "strand"]
    rows = []
    for a, b in itertools.product(firsts, seconds):
        rows.append({"surface": a + "s" + b, "segments": [
            {"form": a, "lexeme": a, "kind": "root"},
            {"form": "s", "lexeme": "s", "kind": "binding"},
            {"form": b, "lexeme": b, "kind": "root"}]})
    for i in range(n):
        rows.append({"surface": f"simplex{i}", "segments": [
            {"form": f"simplex{i}", "lexeme": f"simplex{i}",
             "kind": "root"}]})
        rows.append({"surface": f"derive{i}het", "segments": [
            {"form": f"derive{i}", "lexeme": f"derive{i}", "kind": "root"},
            {"form": "het", "lexeme": "het", "kind": "suffix"}]})
    return rows


class RunnerTest(unittest.TestCase):
    def test_normalize_cohorts_and_boundaries(self):
        compound = normalize({"surface": "skolsbok", "segments": [
            {"form": "skol", "lexeme": "skola", "kind": "root"},
            {"form": "s", "lexeme": "s", "kind": "binding"},
            {"form": "bok", "lexeme": "bok", "kind": "root"}]})
        self.assertEqual(compound["cohort"], "compound")
        self.assertEqual(compound["boundaries"], (5,))
        self.assertEqual(compound["stratum"], "binding_s")
        with self.assertRaises(ValueError):
            normalize({"surface": "x", "segments": [
                {"form": "y", "lexeme": "y", "kind": "root"}]})

    def test_split_deterministic_and_proportioned(self):
        surfaces = [f"word{i}" for i in range(10000)]
        splits = [split_of(s) for s in surfaces]
        self.assertEqual(splits, [split_of(s) for s in surfaces])
        test_share = splits.count("test") / len(splits)
        self.assertTrue(0.17 < test_share < 0.23)

    def test_leakage_assertion_fires(self):
        rows = [normalize(r) for r in mock_rows(10)]
        lexicon = build_lexicon([r for r in rows if r["split"] == "train"])
        assert_no_leakage(rows, lexicon)
        test_row = next(r for r in rows if r["split"] == "test")
        poisoned = dict(lexicon, **{test_row["surface"]: 5})
        with self.assertRaises(AssertionError):
            assert_no_leakage(rows, poisoned)

    def test_underpowered_refuses_to_score(self):
        receipt = run(mock_rows(10))
        self.assertEqual(receipt["status"], "underpowered_not_scored")

    def test_full_mock_run(self):
        receipt = run(mock_rows(2000), allow_underpowered=True)
        self.assertEqual(receipt["status"], "scored")
        self.assertIn("A5", receipt["arms"])
        self.assertIn("diagnostic_A5_nothreshold", receipt)
        self.assertIn("bootstrap_ci", receipt["paired_vs_A0"]["A5"])
        self.assertGreater(receipt["lexicon_size"], 0)


if __name__ == "__main__":
    unittest.main()
