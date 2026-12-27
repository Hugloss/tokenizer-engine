"""EXP008 baseline tests on fictional rows only. No gold data."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import normalize
from exp008_baselines import (build_dp_lexicon, cohort_rows, dp_segment,
                              evaluate, word_f1)
from preflight import family_bucket


def raw(surface, segments):
    return {"surface": surface, "segments": segments}


class BaselineTest(unittest.TestCase):
    def test_dp_segment_finds_lexicon_split(self):
        lexicon = {"bok": 10, "hus": 10, "skol": 10}
        self.assertEqual(dp_segment("bokhus", lexicon), (3,))
        self.assertEqual(dp_segment("skolhus", lexicon), (4,))
        self.assertEqual(dp_segment("xyz", lexicon), ())

    def test_dp_segment_linker_variant(self):
        lexicon = {"bok": 10, "hus": 10}
        self.assertEqual(dp_segment("bokshus", lexicon), (4,))

    def test_word_f1(self):
        self.assertEqual(word_f1((3,), (3,)), 1.0)
        self.assertEqual(word_f1((), ()), 1.0)
        self.assertEqual(word_f1((3,), (4,)), 0.0)
        self.assertAlmostEqual(word_f1((3, 6), (3,)), 2 / 3)

    def test_cohort_root_disjoint_admits_single_bucket_only(self):
        rows = [normalize(raw("bokhus", [
            {"form": "bok", "lexeme": "bok", "kind": "root"},
            {"form": "hus", "lexeme": "hus", "kind": "root"}])),
            normalize(raw("bokbok", [
                {"form": "bok", "lexeme": "bok", "kind": "root"},
                {"form": "bok", "lexeme": "bok", "kind": "root"}]))]
        train, test = cohort_rows(rows, "root_disjoint")
        self.assertEqual(len(train) + len(test), 1)  # one row mixed, one single
        admitted = train + test
        self.assertTrue(all(
            len({family_bucket(lex) for lex in r["lexemes"]}) == 1
            for r in admitted))

    def test_evaluate_whole_word(self):
        rows = [normalize(raw("bokhus", [
            {"form": "bok", "lexeme": "bok", "kind": "root"},
            {"form": "hus", "lexeme": "hus", "kind": "root"}])),
            normalize(raw("hus", [
                {"form": "hus", "lexeme": "hus", "kind": "root"}]))]
        metrics = evaluate(lambda w: (), rows)
        self.assertEqual(metrics["macro_boundary_f1"], 0.0)
        self.assertEqual(metrics["simplex_false_split"], 0.0)
        self.assertEqual(metrics["exact_word_accuracy"], 0.0)

    def test_build_dp_lexicon_skips_single_characters(self):
        rows = [normalize(raw("åhus", [
            {"form": "å", "lexeme": "å", "kind": "root"},
            {"form": "hus", "lexeme": "hus", "kind": "root"}]))]
        self.assertEqual(build_dp_lexicon(rows), {"åhus": 2, "hus": 2})


if __name__ == "__main__":
    unittest.main()
