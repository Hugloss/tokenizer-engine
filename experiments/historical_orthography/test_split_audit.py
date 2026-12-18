import unittest
from split_audit import audit

class SplitAuditTests(unittest.TestCase):
    def setUp(self):
        self.train=[('lif','liv'),('lif','liv'),('var','var')]
    def test_reordered(self):
        self.assertTrue(audit(self.train,self.train[::-1])['identical_row_multiset'])
    def test_multiplicity(self):
        r=audit(self.train,[('lif','liv')]*3+[('var','vär'),('bref','brev')])
        self.assertFalse(r['identical_row_multiset'])
        self.assertEqual(r['shared_pair_types'],1)
        self.assertEqual(r['shared_pair_occurrences'],2)
        self.assertEqual(r['test_rows_with_seen_pair'],3)
        self.assertEqual(r['test_rows_with_seen_source'],4)
    def test_disjoint(self):
        self.assertEqual(audit(self.train,[('bref','brev')])['shared_pair_occurrences'],0)
    def test_same_source_different_target(self):
        r=audit(self.train,[('var','vär')])
        self.assertEqual(r['test_rows_with_seen_source'],1)
        self.assertEqual(r['test_rows_with_seen_pair'],0)

if __name__=='__main__': unittest.main()
