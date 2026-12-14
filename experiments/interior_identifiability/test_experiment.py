"""Independent EXP006 fixture and boundary controls (no fitting required)."""
import unittest
import numpy as np
from fixture import CUES, SPLIT_SIZES, make_splits
from benchmark import histogram_features, parts_at, verify_fixture, wrong_training_labels


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.splits = make_splits()

    def test_split_sizes_classes_and_disjoint_sources(self):
        verify_fixture(self.splits)
        self.assertEqual({k:len(v) for k,v in self.splits.items()}, SPLIT_SIZES)

    def test_interior_changes_label_while_ends_identical(self):
        rows = [r for r in self.splits['test'] if r.context == 96 and len(r.components) == 4]
        self.assertEqual(sorted(r.label for r in rows), [0,1,2])
        self.assertEqual(len({(r.components[0],r.components[-1],r.components[2]) for r in rows}),1)
        ends = histogram_features(rows, 'ends')
        self.assertTrue(np.all(ends == ends[0]))
        all_values = histogram_features(rows, 'all')
        self.assertEqual(len({tuple(v) for v in all_values}),3)

    def test_unicode_boundary_displacement_does_not_change_word(self):
        for row in self.splits['test'][:48]:
            for ablation in ('oracle','shift_one','shift_cue'):
                parts = parts_at(row, ablation)
                self.assertEqual(''.join(parts),row.text)
                self.assertEqual(len(parts),len(row.components))
                self.assertTrue(all(parts))
                self.assertTrue(parts[1].startswith(CUES[row.label]) if ablation=='oracle' else True)
        a = histogram_features(self.splits['test'][:6], 'all')
        b = histogram_features(self.splits['test'][:6], 'all', 'shift_one')
        self.assertFalse(np.array_equal(a,b))

    def test_slot_shape_and_global_invariance_to_corrupt_boundaries(self):
        rows = self.splits['test'][:8]
        for arm in ('ends', 'all','global'):
            v = histogram_features(rows,arm)
            self.assertEqual(v.shape,(8,1024))
            self.assertTrue(np.isfinite(v).all())
        with self.assertRaises(ValueError):
            histogram_features(rows,'ends','shift_one')

    def test_shuffled_training_labels_balanced_and_not_identity(self):
        rows = self.splits['train']
        changed = wrong_training_labels(rows)
        self.assertTrue(np.any(changed != [r.label for r in rows]))
        self.assertEqual(np.bincount(changed, minlength=3).tolist(), [144]*3)


if __name__ == '__main__':
    unittest.main()
