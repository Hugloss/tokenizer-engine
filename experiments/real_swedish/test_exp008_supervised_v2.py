"""EXP008 supervised v2 tests on fictional rows only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp008_supervised_v2 import _lexicon_matches, fit_v2, v2_features


class SupervisedV2Test(unittest.TestCase):
    def test_lexicon_matches_find_longest_touching_entries(self):
        lexicon = ({"bok", "hus", "skol"}, 4)
        self.assertEqual(_lexicon_matches("bokhus", 3, lexicon), (3, 3))
        self.assertEqual(_lexicon_matches("skolhus", 4, lexicon), (4, 3))
        self.assertEqual(_lexicon_matches("xyzhus", 3, lexicon), (0, 3))

    def test_v2_features_include_ngrams_and_lexicon(self):
        lexicon = ({"bok", "hus"}, 3)
        features = v2_features("bokhus", lexicon)
        self.assertEqual(len(features), 5)
        gap3 = features[2]
        self.assertIn("LNG_bok", gap3)
        self.assertIn("RNG_hus", gap3)
        self.assertEqual(gap3["lex_left_len"], "3")
        self.assertEqual(gap3["lex_right_len"], "3")

    def test_fit_v2_accepts_dict_lexicon(self):
        rows = [{"surface": "bokhus", "boundaries": (3,)},
                {"surface": "skolhus", "boundaries": (4,)},
                {"surface": "husbok", "boundaries": (3,)}]
        vectorizer, clf = fit_v2(rows, lexicon={"bok": 5, "hus": 5})
        self.assertIsNotNone(clf)


if __name__ == "__main__":
    unittest.main()
