"""EXP067 runner tests on authored mock rows only. No gold data."""
import itertools
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from audit_exp067 import AuditError, audit
from exp063_runner import build_lexicon, normalize, prepare
from exp067_runner import (DEFAULT_SPAN, aggregate67, make_tokenizer67,
                           paired_ci67, run_test67, run_validation67,
                           score_arm67, select_configuration)


def mock_rows(n=200):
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


class Runner67Test(unittest.TestCase):
    def test_unknown_span_recovers_oov_constituent(self):
        # Train lexicon knows 'bok' (weight high enough for the split
        # path to clear unknown_score) but not 'OOV'.
        lexicon = {"bok": 100}
        row = normalize({"surface": "bokOOV", "segments": [
            {"form": "bok", "lexeme": "bok", "kind": "root"},
            {"form": "OOV", "lexeme": "OOV", "kind": "root"}]})
        per_row, metrics = score_arm67(
            make_tokenizer67(lexicon, "B1"), [row], lexicon)
        self.assertTrue(per_row[0]["unknown_constituent"])
        self.assertTrue(per_row[0]["exact"])  # partial counts as exact
        self.assertTrue(per_row[0]["partial"])
        self.assertEqual(metrics["target_exact"], 1.0)
        _, base = score_arm67(make_tokenizer67(lexicon, "B0"), [row],
                              lexicon)
        self.assertEqual(base["exact_boundary"], 0.0)

    def test_aggregate67_target_split(self):
        per_row = [
            {"cohort": "compound", "unknown_constituent": True,
             "exact": True, "oracle": True, "partial": True,
             "split": True, "unknown": False, "abstained": False,
             "round_trip": True},
            {"cohort": "compound", "unknown_constituent": False,
             "exact": False, "oracle": False, "partial": False,
             "split": False, "unknown": True, "abstained": False,
             "round_trip": True},
            {"cohort": "simplex", "unknown_constituent": False,
             "exact": False, "oracle": False, "partial": True,
             "split": False, "unknown": False, "abstained": False,
             "round_trip": True},
        ]
        metrics = aggregate67(per_row)
        self.assertEqual(metrics["target_exact"], 1.0)
        self.assertEqual(metrics["known_exact"], 0.0)
        self.assertEqual(metrics["simplex_partial"], 1.0)

    def test_select_configuration_guards_then_target(self):
        def cfg(target, eligible):
            return ({"unknown_span_penalty": 0.0,
                     "unknown_span_per_char": 0.05},
                    {"target_exact": target, "eligible": eligible})
        grid = {"B1": {"0.0,0.05": cfg(0.9, False),
                       "1.0,0.1": ({"unknown_span_penalty": 1.0,
                                    "unknown_span_per_char": 0.1},
                                   {"target_exact": 0.5, "eligible": True})},
                "B2": {"0.0,0.05": cfg(0.9, False)}}
        selected = select_configuration(grid)
        self.assertEqual(selected["B1"]["unknown_span_penalty"], 1.0)
        self.assertEqual(selected["B2"], dict(DEFAULT_SPAN))

    def test_paired_ci_unknown_only(self):
        base = [{"cohort": "compound", "surface_hash": "a",
                 "unknown_constituent": True, "exact": False},
                {"cohort": "compound", "surface_hash": "b",
                 "unknown_constituent": False, "exact": False}]
        rows = [{"cohort": "compound", "surface_hash": "a",
                 "unknown_constituent": True, "exact": True},
                {"cohort": "compound", "surface_hash": "b",
                 "unknown_constituent": False, "exact": True}]
        ci = paired_ci67(base, rows, unknown_only=True)
        self.assertEqual((ci["gain"], ci["loss"], ci["n"]), (1, 0, 1))

    def test_auditor_accepts_mock_receipt_and_rejects_corruption(self):
        receipt = run_test67(mock_rows(200), {"B1": dict(DEFAULT_SPAN),
                                              "B2": dict(DEFAULT_SPAN)})
        audit(receipt)
        for mutate in (
                lambda r: r["arms"]["B1"].update(target_exact=-1.0),
                lambda r: r["paired_vs_B0"]["B1"]["all_compounds"].update(
                    gain=-1),
                lambda r: r.update(promotion_eligible=True),
                lambda r: r["arms"].clear(),
                lambda r: r["predictions"].pop("B2"),
                lambda r: r["paired_vs_B0"].clear(),
                lambda r: r["predictions"]["B1"][0].update(unknown_constituent=1),
                lambda r: r["predictions"]["B2"].reverse(),
                lambda r: r["test_cohorts"].clear(),
                lambda r: r["selection"]["B1"].update(unknown_span_penalty=9),
                lambda r: r.pop("selection")):
            corrupted = json.loads(json.dumps(receipt))
            mutate(corrupted)
            with self.assertRaises(AuditError):
                audit(corrupted)

    def test_validation_then_test_on_mock(self):
        rows = mock_rows(200)
        validation = run_validation67(rows)
        self.assertEqual(validation["status"], "validation_only")
        self.assertEqual(set(validation["selection"]), {"B1", "B2"})
        self.assertEqual(len(validation["grid"]["B1"]), 12)
        receipt = run_test67(rows, validation["selection"])
        self.assertEqual(receipt["status"], "scored")
        self.assertIn("B1", receipt["arms"])
        self.assertIn("target", receipt["paired_vs_B0"]["B1"])


if __name__ == "__main__":
    unittest.main()
