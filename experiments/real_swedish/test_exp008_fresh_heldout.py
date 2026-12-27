"""Fresh held-out tests on fictional rows only. No gold data."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp008_fresh_heldout import FRESH_SALT, fresh_split, run


def row(surface, cuts):
    parts, prev = [], 0
    for cut in (*cuts, len(surface)):
        parts.append(surface[prev:cut])
        prev = cut
    return {"surface": surface, "boundaries": tuple(cuts),
            "cohort": "compound", "lexemes": tuple(parts)}


class FreshHeldoutTest(unittest.TestCase):
    def test_fresh_split_is_deterministic_and_partitioned(self):
        surfaces = [f"word{i}" for i in range(1000)]
        splits = [fresh_split(s) for s in surfaces]
        self.assertEqual(splits, [fresh_split(s) for s in surfaces])
        self.assertEqual(set(splits), {"train", "validation", "test"})
        self.assertTrue(0.17 < splits.count("test") / len(splits) < 0.23)
        self.assertNotEqual(FRESH_SALT, "EXP063-surface-v1|")

    def test_run_on_fixtures_returns_all_arms(self):
        rows = [row("bokhus", (3,)), row("skolhus", (4,)),
                row("husbok", (3,)), row("bokbok", (3,)),
                row("skolbok", (4,)), row("hus hus".replace(" ", ""), (3,))]
        results = run(rows)
        self.assertEqual(set(results["cohorts"]),
                         {"train", "validation", "test"})
        for arm in ("supervised_v1", "char_lexicon_dp", "whole_word"):
            self.assertIn(arm, results)


if __name__ == "__main__":
    unittest.main()
