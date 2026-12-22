"""Controls for the EXP064 generator/harness. Synthetic mechanism checks."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from generator import generate          # noqa: E402
from harness import (ARMS, make_tokenizer, mcnemar_power_n,  # noqa: E402
                     paired_diff, score_arm)

SMALL = {"n_train_compounds": 300, "n_test_compounds": 200,
         "n_simplex": 60, "n_derivations": 40}


class GeneratorTest(unittest.TestCase):
    def test_deterministic_per_seed(self):
        lex_a, rows_a = generate(7, 300, **SMALL)
        lex_b, rows_b = generate(7, 300, **SMALL)
        self.assertEqual(lex_a, lex_b)
        self.assertEqual([r["surface"] for r in rows_a],
                         [r["surface"] for r in rows_b])

    def test_test_compounds_disjoint_from_lexicon_wholes(self):
        lexicon, rows = generate(11, 300, **SMALL)
        surfaces = [r["surface"] for r in rows if r["cohort"] == "compound"]
        self.assertTrue(set(surfaces).isdisjoint(lexicon))
        self.assertEqual(len(rows), len({r["surface"] for r in rows}))
        for cohort in ("compound", "simplex", "derivation"):
            expected = SMALL["n_test_compounds" if cohort == "compound" else
                             "n_simplex" if cohort == "simplex" else "n_derivations"]
            self.assertEqual(sum(r["cohort"] == cohort for r in rows), expected)

    def test_historical_sampling_is_explicit(self):
        _, rows = generate(1, 500, version=1)
        self.assertEqual(len(rows), 4489)
        self.assertEqual(len({r["surface"] for r in rows}), 4245)

    def test_boundaries_inside_surface(self):
        _, rows = generate(13, 300, **SMALL)
        for row in rows:
            for boundary in row["boundaries"]:
                self.assertGreater(boundary, 0)
                self.assertLess(boundary, len(row["surface"]))
            self.assertEqual(list(row["boundaries"]),
                             sorted(row["boundaries"]))

    def test_unknown_constituent_stratum_present(self):
        _, rows = generate(17, 500, **SMALL)
        strata = [r["stratum"] for r in rows]
        self.assertTrue(any("unknown_constituent" in s for s in strata))


class HarnessTest(unittest.TestCase):
    def test_cumulative_arm_never_loses_much_to_default(self):
        lexicon, rows = generate(19, 500, **SMALL)
        per_row = {}
        for arm in ("A0", "A5", "A7"):
            per_row[arm], agg = score_arm(make_tokenizer(lexicon, arm), rows)
            self.assertEqual(agg["round_trip_rate"], 1.0)
        diff = paired_diff(per_row["A0"], per_row["A7"])
        self.assertGreater(diff["gain"], diff["loss"])

    def test_arms_match_protocol(self):
        self.assertEqual(sorted(ARMS),
                         ["A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7"])
        self.assertEqual(ARMS["A0"], {})

    def test_mcnemar_power(self):
        # Larger discordance at fixed delta needs more rows; delta above
        # the discordant rate is undetectable.
        self.assertGreater(mcnemar_power_n(0.20, 0.02),
                           mcnemar_power_n(0.10, 0.02))
        self.assertIsNone(mcnemar_power_n(0.01, 0.02))
        self.assertGreater(mcnemar_power_n(0.10, 0.01), 200)


if __name__ == "__main__":
    unittest.main()
