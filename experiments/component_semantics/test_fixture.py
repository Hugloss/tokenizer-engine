import unittest
from collections import Counter
from fixture import COUNTS, TRACKS, make_splits, partition

class FixtureTests(unittest.TestCase):
    def test_sizes_and_balanced_classes_and_counts(self):
        expected = {"train":540,"validation_recombination":180,"test_recombination":180,
                    "validation_unseen":396,"test_modifier":180,"test_head":180,"test_both":36}
        for track in TRACKS:
            with self.subTest(track=track):
                splits = make_splits(track)
                self.assertEqual({k:len(v) for k,v in splits.items()},expected)
                for cohort,rows in splits.items():
                    cells = Counter((r.label,len(r.components)) for r in rows)
                    self.assertEqual(set(cells),{(label,count) for label in range(12) for count in COUNTS})
                    self.assertEqual(len(set(cells.values())),1)

    def test_constituent_and_full_form_separation(self):
        for track in TRACKS:
            splits = make_splits(track)
            train = splits['train']
            mids = {r.modifier for r in train}
            heads = {r.head for r in train}
            for cohort in ('test_modifier','test_both'):
                self.assertFalse(mids & {r.modifier for r in splits[cohort]})
            for cohort in ('test_head','test_both'):
                self.assertFalse(heads & {r.head for r in splits[cohort]})
            surfaces = [r.text for rows in splits.values() for r in rows]
            self.assertEqual(len(surfaces),len(set(surfaces)))
            self.assertTrue(all(r.text==''.join(r.components) for rows in splits.values() for r in rows))

    def test_partition_has_no_validation_test_mixing(self):
        self.assertIsNone(partition(5,6))
        self.assertIsNone(partition(6,5))
        self.assertEqual(partition(6,6),'test_both')
        self.assertEqual(partition(5,5),'validation_unseen')

if __name__ == '__main__':
    unittest.main()
