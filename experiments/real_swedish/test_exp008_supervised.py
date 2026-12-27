"""EXP008 supervised-arm tests on fictional rows only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import normalize
from exp008_supervised import (fit, gap_features, predict,
                               select_threshold, training_data)


def row(surface, cuts):
    parts, prev = [], 0
    for cut in (*cuts, len(surface)):
        parts.append(surface[prev:cut])
        prev = cut
    return {"surface": surface, "boundaries": tuple(cuts),
            "cohort": "compound", "lexemes": tuple(parts),
            "segments": [{"form": p, "lexeme": p, "kind": "root"}
                         for p in parts]}


class SupervisedTest(unittest.TestCase):
    def test_gap_features_cover_every_gap(self):
        features = gap_features("bokhus")
        self.assertEqual(len(features), 5)
        self.assertEqual(features[2]["cross1"], "k|h")

    def test_training_data_labels_match_boundaries(self):
        features, labels = training_data([row("bokhus", (3,))])
        self.assertEqual(labels.tolist(), [0, 0, 1, 0, 0])

    def test_fit_and_predict_recover_training_pattern(self):
        rows = [row("bokhus", (3,)), row("skolhus", (4,)),
                row("husbok", (3,)), row("bokbok", (3,))]
        vectorizer, clf = fit(rows)
        self.assertEqual(predict("bokhus", vectorizer, clf, 0.5), (3,))
        self.assertLessEqual(len(predict("bokhus", vectorizer, clf, 0.0)), 3)

    def test_select_threshold_returns_grid_value(self):
        rows = [row("bokhus", (3,)), row("skolhus", (4,))]
        vectorizer, clf = fit(rows)
        threshold, _metrics = select_threshold(vectorizer, clf, rows)
        self.assertIn(threshold, (0.3, 0.4, 0.5, 0.6, 0.7))


if __name__ == "__main__":
    unittest.main()
