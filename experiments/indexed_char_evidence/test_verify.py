import unittest
from verify import valid_summary


class VerificationSummaryTests(unittest.TestCase):
    def test_clean(self):
        self.assertTrue(valid_summary("Ran 1 test in 0.001s\n\nOK\n", 1))
        self.assertTrue(valid_summary("Ran 5 tests in 0.001s\n\nOK\n", 5))

    def test_incomplete(self):
        for output in ("", "OK", "Ran 0 tests in 0.0s\n\nOK",
                       "Ran 4 tests in 0.0s\n\nOK",
                       "Ran 5 tests in 0.0s\n\nOK (skipped=1)",
                       "Ran 5 tests in 0.0s\n\nFAILED (failures=1)",
                       "Ran 5 tests in 0.0s\nRan 5 tests in 0.0s\nOK"):
            with self.subTest(output=output):
                self.assertFalse(valid_summary(output, 5))


if __name__ == "__main__":
    unittest.main()
