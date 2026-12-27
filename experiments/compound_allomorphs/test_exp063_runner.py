"""Mock-row tests for the EXP063 runner. No gold data involved."""
import itertools
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from harness import aggregate, bootstrap_ci, paired_diff
from audit_exp063 import AuditError, audit
from exp063_runner import (Unalignable, assert_no_leakage, build_lexicon,
                           derivation_guard, error_census, feasibility,
                           normalize, root_bucket, root_disjoint_rows, run,
                           run_validation, split_of, threshold_census)


def seg(form, lexeme, kind="root"):
    return {"form": form, "lexeme": lexeme, "kind": kind}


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

    def test_case_insensitive_alignment_only_when_flagged(self):
        segments = [seg("skol", "skola"), seg("s", "s", "binding"),
                    seg("bok", "bok")]
        aligned = normalize({"surface": "Skolsbok", "segments": segments,
                             "case_insensitive_alignment": True})
        self.assertEqual(aligned["boundaries"], (5,))
        self.assertEqual(aligned["cohort"], "compound")
        self.assertEqual(aligned["surface"], "Skolsbok")
        with self.assertRaises(Unalignable):
            normalize({"surface": "Skolsbok", "segments": segments})
        with self.assertRaises(Unalignable):
            normalize({"surface": "Skolxbok", "segments": segments,
                       "case_insensitive_alignment": True})

    def test_explicit_cohort_overrides_structure(self):
        derived = [seg("derive", "derive"), seg("het", "het", "suffix")]
        self.assertEqual(normalize({"surface": "derivehet",
                                    "segments": derived})["cohort"],
                         "derivation")
        self.assertEqual(normalize({"surface": "derivehet",
                                    "segments": derived,
                                    "cohort": "compound"})["cohort"],
                         "compound")
        two_roots = [seg("bok", "bok"), seg("hus", "hus")]
        self.assertEqual(normalize({"surface": "bokhus",
                                    "segments": two_roots,
                                    "cohort": "simplex"})["cohort"],
                         "simplex")
        # An unrecognised cohort value falls back to structure.
        self.assertEqual(normalize({"surface": "bokhus",
                                    "segments": two_roots,
                                    "cohort": "bogus"})["cohort"],
                         "compound")

    def test_mechanisms_from_form_lexeme_contrast(self):
        cases = [
            # (surface, segments, expected mechanisms)
            ("barnakara", [seg("barn", "barn"), seg("a", "a", "binding"),
                           seg("kara", "kara")], ("a_link",)),
            ("skolsbok", [seg("skol", "skola"), seg("s", "s", "binding"),
                          seg("bok", "bok")], ("drop_final_vowel", "s_link")),
            ("pojksvän", [seg("pojk", "pojke"), seg("s", "s", "binding"),
                          seg("vän", "vän")], ("drop_e_s", "s_link")),
            ("kyrkogård", [seg("kyrko", "kyrka"), seg("gård", "gård")],
             ("replace_final_a",)),
            ("gatukök", [seg("gatu", "gata"), seg("kök", "kök")],
             ("replace_final_a",)),
            ("skolbok", [seg("skol", "skola"), seg("bok", "bok")],
             ("drop_final_vowel",)),
            ("äggula", [seg("ägg", "ägg"), seg("ula", "gula")],
             ("degemination",)),
            ("bokhus", [seg("bok", "bok"), seg("hus", "hus")], ()),
            ("skola", [seg("skola", "skola")], ()),
        ]
        for surface, segments, expected in cases:
            with self.subTest(surface=surface):
                self.assertEqual(
                    normalize({"surface": surface,
                               "segments": segments})["mechanisms"], expected)

    def test_mechanisms_require_implemented_transition_guards(self):
        # Non-a/e vowel drops are not the allow_drop_final_vowel arm.
        self.assertEqual(normalize({"surface": "bilhus", "segments": [
            seg("bil", "bili"), seg("hus", "hus")]})["mechanisms"], ())
        # Lexemes shorter than 4 do not realise a vowel drop / drop-e-s.
        self.assertEqual(normalize({"surface": "ekshus", "segments": [
            seg("ek", "eke"), seg("s", "s", "binding"),
            seg("hus", "hus")]})["mechanisms"], ("s_link",))
        # Degemination needs the dropped initial to duplicate the
        # previous piece's doubled final consonant: äggula from
        # ägg + gula is degemination, but ägg + hula (h dropped) is not.
        self.assertEqual(normalize({"surface": "äggula", "segments": [
            seg("ägg", "ägg"), seg("ula", "hula")]})["mechanisms"], ())
        # Unmapped binding morphemes keep an explicit label.
        self.assertEqual(normalize({"surface": "bokohus",
                                    "segments": [seg("bok", "bok"),
                                                 seg("o", "o", "binding"),
                                                 seg("hus", "hus")]})["mechanisms"],
                         ("binding_o",))

    def test_aggregate_mechanism_breakdown(self):
        def row(mechanisms, exact, oracle, cohort="compound"):
            return {"cohort": cohort, "stratum": "direct",
                    "mechanisms": mechanisms, "exact": exact,
                    "oracle": oracle, "unknown": not exact, "split": exact,
                    "tp": 1, "fp": 0, "fn": 0, "lexeme_exact": exact,
                    "abstained": False, "decide_exact": exact,
                    "round_trip": True}
        per_row = [row(("s_link",), True, True),
                   row(("s_link", "drop_final_vowel"), False, True),
                   row(("drop_final_vowel",), False, False),
                   row(("s_link",), True, True, cohort="simplex")]
        mech = aggregate(per_row)["mechanisms"]
        self.assertEqual(mech["s_link"], {"n": 2, "exact": 0.5, "oracle": 1.0})
        self.assertEqual(mech["drop_final_vowel"],
                         {"n": 2, "exact": 0.0, "oracle": 0.5})
        # Rows without a mechanisms key are tolerated.
        self.assertEqual(aggregate([dict(per_row[0]) | {"mechanisms": ()}])
                         ["mechanisms"], {})

    def test_feasibility_mechanism_support(self):
        rows = ([{"cohort": "compound", "stratum": "direct",
                  "mechanisms": ("replace_final_a",)}] * 2
                + [{"cohort": "compound", "stratum": "binding_s",
                    "mechanisms": ("s_link",)}] * 35)
        report = feasibility(rows)
        self.assertEqual(report["mechanisms"],
                         {"replace_final_a": 2, "s_link": 35})
        self.assertEqual(report["mechanisms_below_30"], ["replace_final_a"])
        # Missing mechanisms key falls back to empty support.
        self.assertEqual(feasibility([{"cohort": "compound",
                                       "stratum": "direct"}])["mechanisms"],
                         {})

    def test_root_disjoint_admission_requires_single_bucket(self):
        pool = ["bok", "hus", "väg", "sol", "berg", "skog"]
        first = pool[0]
        other = next(lex for lex in pool if root_bucket(lex) != root_bucket(first))
        rows = [{"cohort": "compound", "lexemes": (first, other)},
                {"cohort": "compound", "lexemes": (first, first)},
                {"cohort": "simplex", "lexemes": (first,)}]
        admitted, excluded = root_disjoint_rows(rows)
        self.assertEqual(len(admitted), 1)
        self.assertEqual(excluded, 1)
        self.assertEqual(admitted[0]["root_split"], root_bucket(first))
        self.assertTrue(all(root_bucket(lex) == admitted[0]["root_split"]
                            for lex in admitted[0]["lexemes"]))

    def test_error_census_partitions_failures(self):
        per_row = [
            {"cohort": "compound", "exact": False, "oracle": False},
            {"cohort": "compound", "exact": False, "oracle": True},
            {"cohort": "compound", "exact": True, "oracle": True},
            {"cohort": "simplex", "exact": False, "oracle": False},
        ]
        rows = [{"cohort": "compound", "lexemes": ("oov",)},
                {"cohort": "compound", "lexemes": ("bok",)},
                {"cohort": "compound", "lexemes": ("bok",)},
                {"cohort": "simplex", "lexemes": ()}]
        census = error_census(per_row, rows, {"bok": 2})
        self.assertEqual(census, {"unknown_constituent": 1, "ranking": 1,
                                  "coverage": 0})
        self.assertEqual(sum(census.values()), 2)

    def test_validation_run_touches_no_test_rows(self):
        receipt = run_validation(mock_rows(2000))
        self.assertEqual(receipt["format"], "EXP063-validation-v1")
        self.assertEqual(receipt["status"], "validation_only")
        self.assertFalse(receipt["promotion_eligible"])
        self.assertIn("A5", receipt["arms"])
        self.assertEqual(set(receipt["uniform_weight_sensitivity"]),
                         {"A0", "A5"})
        self.assertEqual(len(receipt["A5_penalty_grid"]), 15)
        # No test surface hash leaks into validation predictions.
        self.assertTrue(all(r["cohort"] in ("compound", "simplex",
                                            "derivation")
                            for r in receipt["predictions"]["A5"]))

    def test_auditor_accepts_mock_receipt_and_rejects_corruption(self):
        receipt = run(mock_rows(2000), allow_underpowered=True)
        audit(receipt)
        for mutate in (
                lambda r: r["paired_vs_A0"].pop("A3"),
                lambda r: r["arms"].pop("A6"),
                lambda r: r["derivation_guard"].update(alerts=["unexpected"]),
                lambda r: r["arms"]["A5"].update(exact_boundary=-1.0),
                lambda r: r["error_census_A5"].update(coverage=999),
                lambda r: r["diagnostic_config"].update(
                    cannot_promote=False),
                lambda r: r.update(promotion_eligible=True)):
            corrupted = json.loads(json.dumps(receipt))
            mutate(corrupted)
            with self.assertRaises(AuditError):
                audit(corrupted)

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

    def test_lexicon_excludes_single_character_forms(self):
        # split_of("bok") == "train" (see test_hash_partitions).
        rows = [{"surface": "bok", "lexemes": ("å", "bok"),
                 "split": "train"}]
        self.assertEqual(build_lexicon(rows), {"bok": 3})
        assert_no_leakage(rows, {"bok": 3})
        with self.assertRaises(AssertionError):
            assert_no_leakage(rows, {"å": 1, "bok": 3})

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
