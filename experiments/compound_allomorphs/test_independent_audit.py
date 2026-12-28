"""Independent auditor controls: mock receipts only, no gold data.

The auditor is exercised against receipts produced by the real
runner on authored mock rows, plus tamper controls. Passing here
proves internal consistency only -- never gold accuracy, and the
private EXP063 receipt remains unverified until the owner supplies
it (see RESULTS_063.md).
"""
import itertools
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import run
from independent_audit import (IndependentAuditError, aggregate_only_summary,
                               audit)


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


class IndependentAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = run(mock_rows(400), allow_underpowered=True)

    def test_accepts_runner_mock_receipt(self):
        audit(self.receipt)

    def test_rejects_tampered_metrics(self):
        # Sentinels are chosen distinct from any value a mock run
        # could legitimately produce (mock arms are often perfect).
        for mutate in (
                lambda r: r["predictions"]["A0"][0].pop("surface_hash"),
                lambda r: r["predictions"]["A1"].append(r["predictions"]["A1"][0]),
                lambda r: r["predictions"]["diagnostic_A5_nothreshold"].reverse(),
                lambda r: r["A5_threshold_census"].update(recovered_top1=-1),
                lambda r: r["predictions"]["A5"][0].update(tp=True),
                lambda r: r["arms"]["A5"].update(exact_boundary=0.25),
                lambda r: r["arms"]["A0"].update(n_compound=999),
                lambda r: r["diagnostic_A5_nothreshold"].update(
                    boundary_f1=0.25),
                lambda r: r["paired_vs_A0"]["A3"].update(gain=12345),
                lambda r: r["paired_vs_A0"]["A3"]["bootstrap_ci"].update(
                    lo=-0.5),
                lambda r: r["error_census_A5"].update(coverage=999),
                lambda r: r["error_census_A5"].pop("ranking"),
                lambda r: r["derivation_guard"].update(alerts=["A0"]),
                lambda r: r["derivation_guard"]["per_arm"]["A5"].update(
                    increase_over_A0_pp=99.0),
                lambda r: r.update(promotion_eligible=True),
                lambda r: r["diagnostic_config"].update(
                    cannot_promote=False),
                lambda r: r["arms"]["A1"].update(seconds=-1.0),
                lambda r: r["arms"].pop("A6"),
                lambda r: r["predictions"].pop("A2"),
                lambda r: r["root_disjoint"]["arms"]["A5"].update(
                    n_simplex=3),
                lambda r: r["root_disjoint"]["arms"]["A0"].update(
                    n_compound=999),
                lambda r: r["root_disjoint"]["arms"]["A0"].update(
                    round_trip_rate=0.5),
                lambda r: r["root_disjoint"]["arms"].pop("A5")):
            corrupted = json.loads(json.dumps(self.receipt))
            mutate(corrupted)
            with self.subTest(mutate=mutate), self.assertRaises(
                    IndependentAuditError):
                audit(corrupted)

    def test_aggregate_only_summary_exposes_no_rows(self):
        copy = json.loads(json.dumps(self.receipt))
        copy["root_disjoint"]["private"] = "private-marker"
        summary = aggregate_only_summary(copy)
        self.assertNotIn("private-marker", json.dumps(summary))
        self.assertNotIn("strata", summary["arms"]["A0"])
        self.assertNotIn("predictions", summary)
        self.assertNotIn('"predictions"', json.dumps(summary))
        self.assertNotIn("surface_hash", json.dumps(summary))
        self.assertNotIn("simplex0", json.dumps(summary))
        self.assertEqual(summary["arms"]["A0"]["n_compound"],
                         self.receipt["arms"]["A0"]["n_compound"])
        self.assertEqual(summary["paired_vs_A0"]["A5"]["gain"],
                         self.receipt["paired_vs_A0"]["A5"]["gain"])
        self.assertEqual(summary["derivation_guard"],
                         self.receipt["derivation_guard"])
        self.assertFalse(summary["promotion_eligible"])

    def test_summary_rejects_tampered_receipt(self):
        corrupted = json.loads(json.dumps(self.receipt))
        corrupted["arms"]["A0"]["exact_boundary"] = 0.25
        with self.assertRaises(IndependentAuditError):
            aggregate_only_summary(corrupted)

    def test_rejects_unscored_receipt(self):
        with self.assertRaises(IndependentAuditError):
            audit({"status": "underpowered_not_scored",
                   "promotion_eligible": False})

    def test_does_not_import_shared_helpers(self):
        # The independence claim is structural: the auditor source
        # must not import the runner's scoring helpers or the package.
        import_lines = [
            line for line in Path(__file__).with_name(
                "independent_audit.py").read_text(encoding="utf-8").splitlines()
            if line.startswith(("import ", "from "))]
        joined = "\n".join(import_lines)
        for forbidden in ("harness", "exp063_runner", "tokenizer_engine"):
            self.assertNotIn(forbidden, joined)


if __name__ == "__main__":
    unittest.main()
