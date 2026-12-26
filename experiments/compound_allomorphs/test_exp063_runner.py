"""Mock-row tests for the EXP063 runner. No gold data involved."""
import itertools
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from harness import aggregate, bootstrap_ci, paired_diff
from exp063_runner import (assert_no_leakage, build_lexicon, derivation_guard,
                           feasibility, normalize, run, split_of, threshold_census)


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
    def test_derivation_guard_uses_exact_counts_before_rounding(self):
        arms = {f"A{i}": {"derivation_split": 0.1, "n_derivation": 25000}
                for i in range(7)}
        arms["A1"]["derivation_split"] = 3750 / 25000
        arms["A2"]["derivation_split"] = 3751 / 25000
        guard = derivation_guard(arms)
        self.assertEqual(guard["alerts"], ["A2"])
        self.assertGreater(guard["per_arm"]["A2"]["increase_over_A0_pp"], 5)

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

    def test_prefix_is_not_a_compound_boundary(self):
        prefix = {"form": "för", "lexeme": "för", "kind": "prefix"}
        root = {"form": "hus", "lexeme": "hus", "kind": "root"}
        derived = normalize({"surface": "förhus", "segments": [prefix, root]})
        self.assertEqual(derived["boundaries"], ())
        self.assertEqual(derived["cohort"], "derivation")
        with self.assertRaises(ValueError):
            normalize({"surface": "för", "segments": [prefix]})
        with self.assertRaises(ValueError):
            normalize({"surface": "hus", "segments": [dict(root, kind="typo")]})

    def test_hash_partitions(self):
        self.assertEqual(split_of("bok"), "train")
        self.assertEqual(split_of("väg"), "validation")
        self.assertEqual(split_of("bokhus"), "test")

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

    def test_train_constituent_overlap_and_poisoned_weights(self):
        rows = [
            {"surface": "väghus", "lexemes": ("väg", "hus"), "split": "train"},
            {"surface": "väg", "lexemes": ("väg",), "split": "validation"},
            {"surface": "barnhus", "lexemes": ("bokhus",), "split": "train"},
            {"surface": "bokhus", "lexemes": ("bok", "hus"), "split": "test"},
        ]
        lexicon = build_lexicon([rows[0], rows[2]])
        assert_no_leakage(rows, lexicon)
        for key in ("väg", "bokhus", "bok", "other"):
            with self.assertRaises(AssertionError):
                assert_no_leakage(rows, {**lexicon, key: 99})
        with self.assertRaises(ValueError):
            build_lexicon(rows)

    def test_duplicate_and_ambiguous_surfaces_do_not_inflate_support(self):
        def row(*words):
            return {"surface": "".join(words),
                    "segments": [{"form": w, "lexeme": w, "kind": "root"}
                                 for w in words]}
        repeated = [row("bok", "hus")] * 200
        report = run(repeated)
        self.assertEqual(report["feasibility"]["test_cohorts"], {"compound": 1})
        bad = dict(row("hus"), surface="mismatch")
        report = run(repeated + [row("bokhus"), bad])
        self.assertEqual(report["inventory"]["ambiguous_surfaces"], 1)
        self.assertEqual(report["inventory"]["unalignable"], 1)
        self.assertEqual(report["feasibility"]["test_cohorts"], {})

    def test_comparisons_reject_missing_and_misaligned_rows(self):
        a = {"cohort": "compound", "surface_hash": "a", "exact": True}
        for compare in (paired_diff, bootstrap_ci):
            for other in ([], [dict(a, surface_hash="b")]):
                with self.assertRaises(ValueError):
                    compare([a], other)

    def test_underpowered_refuses_to_score(self):
        receipt = run(mock_rows(10))
        self.assertEqual(receipt["status"], "underpowered_not_scored")

    def test_override_cannot_score_an_empty_compound_cohort(self):
        for rows in ([], [{"surface": "bokhus", "segments": [
                {"form": "bokhus", "lexeme": "bokhus", "kind": "root"}]}]):
            receipt = run(rows, allow_underpowered=True)
            self.assertEqual(receipt["status"], "underpowered_not_scored")
            self.assertFalse(receipt["underpowered_override"])
            self.assertNotIn("arms", receipt)

    def test_amendment_a1_feasibility_framing(self):
        def rows(n):
            return [{"cohort": "compound", "stratum": "direct"}] * n
        small = feasibility(rows(200))
        self.assertEqual(small["framing"], "estimation")
        self.assertEqual(small["compound_test_rows"], 200)
        # 200 rows detect only ~4.85pp at 80% power (discordant 0.06).
        self.assertAlmostEqual(small["minimum_detectable_delta_pp"], 4.85,
                               places=1)
        large = feasibility(rows(1200))
        self.assertEqual(large["framing"], "promotion_gating")
        self.assertLess(large["minimum_detectable_delta_pp"], 2.0)
        self.assertIsNone(feasibility([])["minimum_detectable_delta_pp"])
        self.assertIsNone(feasibility(rows(130))["minimum_detectable_delta_pp"])
        self.assertLessEqual(feasibility(rows(131))["minimum_detectable_delta_pp"], 6)

    def test_threshold_census_partitions_only_a5_compound_failures(self):
        primary = [dict(surface_hash=str(i), cohort="compound", exact=False,
                        oracle=i == 1) for i in range(6)]
        primary[4].update(exact=True, oracle=True)
        primary[5]["cohort"] = "simplex"
        diagnostic = [dict(row, exact=i in (0, 4), oracle=i in (0, 1, 2, 4))
                      for i, row in enumerate(primary)]
        self.assertEqual(threshold_census(primary, diagnostic), {
            "recovered_top1": 1, "already_in_top8": 1,
            "recovered_top8_only": 1, "outside_both_top8": 1})
        with self.assertRaises(ValueError):
            threshold_census(primary, diagnostic[::-1])

    def test_mock_run_identifies_a_threshold_loss(self):
        # Train-only weights of 3 give 2*log(4) - 2 - 0.8 < 0.
        def segment(form, kind="root"):
            return {"form": form, "lexeme": form, "kind": kind}
        rows = [{"surface": word, "segments": [segment(word)]}
                for word in ("dag", "bok")]
        rows.append({"surface": "dagsbok", "segments": [
            segment("dag"), segment("s", "binding"), segment("bok")]})
        receipt = run(rows, allow_underpowered=True)
        self.assertEqual(receipt["arms"]["A5"]["exact_boundary"], 0)
        self.assertEqual(receipt["diagnostic_A5_nothreshold"]["exact_boundary"], 1)
        self.assertEqual(receipt["A5_threshold_census"]["recovered_top1"], 1)
        self.assertEqual(sum(receipt["A5_threshold_census"].values()), 1)

    def test_amendment_a3_derivation_guard_alert(self):
        arms = {arm: {"derivation_split": 0.10, "n_derivation": 100}
                for arm in ("A0", "A1", "A2", "A3", "A4", "A5", "A6")}
        arms["A5"]["derivation_split"] = 0.17   # +7pp: alerts
        arms["A2"]["derivation_split"] = 0.14   # +4pp: no alert
        guard = derivation_guard(arms)
        self.assertEqual(guard["alerts"], ["A5"])
        self.assertEqual(guard["threshold_pp"], 5.0)
        self.assertAlmostEqual(
            guard["per_arm"]["A5"]["increase_over_A0_pp"], 7.0)

    def test_full_mock_run(self):
        receipt = run(mock_rows(2000), allow_underpowered=True)
        self.assertEqual(receipt["format"], "EXP063-mock-v4")
        self.assertEqual(receipt["status"], "scored")
        self.assertIn("A5", receipt["arms"])
        self.assertIn("diagnostic_A5_nothreshold", receipt)
        self.assertTrue(receipt["diagnostic_config"]["cannot_promote"])
        self.assertIn("derivation_guard", receipt)
        self.assertIn(receipt["feasibility"]["framing"],
                      ("estimation", "promotion_gating"))
        self.assertIn("bootstrap_ci", receipt["paired_vs_A0"]["A5"])
        self.assertGreater(receipt["lexicon_size"], 0)
        self.assertTrue(receipt["underpowered_override"])
        self.assertFalse(receipt["promotion_eligible"])
        self.assertNotIn("simplex123", json.dumps(receipt))
        for arm, metrics in receipt["arms"].items():
            predictions = receipt["predictions"][arm]
            self.assertEqual(aggregate(predictions, metrics["seconds"]), metrics)
            self.assertTrue(all("ranked" in r and "surface_hash" in r
                                for r in predictions))


if __name__ == "__main__":
    unittest.main()
