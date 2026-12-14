"""EXP007 nonoracle boundary unit controls, without fitting."""
import unittest
import numpy as np
from benchmark import (boundary_training, gap_features, gold_gaps, make_splits,
                       segment_at, task_features, uniform_cuts, boundary_metrics)
from fixture import Row


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.splits=make_splits()

    def test_gold_gaps_are_unicode_codepoint_aligned_and_reversible(self):
        for rows in self.splits.values():
            for row in rows:
                cuts=gold_gaps(row)
                self.assertEqual(segment_at(row.text,cuts),row.components)
                self.assertEqual(len(cuts),len(row.components)-1)

    def test_gap_features_never_read_labels_or_gold_boundaries(self):
        row=self.splits['test'][0]
        spoof=Row(text=row.text,components=('broken','boundary'),label=999,
                  context=999,source_id='spoof')
        self.assertEqual(gap_features(row.text),gap_features(spoof.text))
        self.assertEqual(len(gap_features(row.text)),len(row.text)-1)

    def test_training_shuffle_preserves_per_word_positive_counts(self):
        rows=self.splits['train'][:12]
        f,a=boundary_training(rows)
        g,b=boundary_training(rows,shuffled=True)
        self.assertEqual(f,g)
        self.assertTrue(np.any(a!=b))
        start=0
        for row in rows:
            stop=start+len(row.text)-1
            self.assertEqual(int(a[start:stop].sum()),int(b[start:stop].sum()))
            start=stop

    def test_equal_thirds_is_oracle_free_and_reversible(self):
        for row in self.splits['test'][:25]:
            cuts=uniform_cuts(row)
            self.assertEqual(len(cuts),2)
            self.assertEqual(''.join(segment_at(row.text,cuts)),row.text)

    def test_task_features_match_oracle_shape_and_boundary_f1(self):
        rows=self.splits['test'][:6]
        cuts=[gold_gaps(r) for r in rows]
        feats=task_features(rows,cuts)
        self.assertEqual(feats.shape,(6,1024))
        self.assertTrue(np.isfinite(feats).all())
        scores=boundary_metrics(rows,cuts)
        self.assertEqual(scores['exact'],6)
        self.assertEqual(scores['f1'],1.0)


if __name__=='__main__':
    unittest.main()
