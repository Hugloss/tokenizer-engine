"""Preserve known negative exploratory failures; do not launder into test."""

import unittest
from challenges import run_challenges


class ChallengeTests(unittest.TestCase):
    def test_exploratory_abstentions_stay_visible(self):
        rows = run_challenges()
        self.assertEqual(len(rows), 7)
        failures = [r for r in rows if r[1] != (r[2] or "ambiguous")]
        # No model retraining or changing the frozen scoring rules to pass these.
        self.assertGreaterEqual(len(failures), 4)


if __name__ == "__main__":
    unittest.main()
