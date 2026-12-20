import itertools
import unittest
from metrics import paired


class PairedTests(unittest.TestCase):
    def test_exhaustive(self):
        labels = (0, 1, 2)
        seq = tuple(itertools.product(labels, repeat=3))
        for g, b, c in itertools.product(seq, repeat=3):
            r = paired(g, b, c, labels)
            self.assertEqual(sum(r[k] for k in ('both_correct', 'corrected', 'regressed', 'both_wrong')), 3)
            self.assertEqual(r['net_correct'], r['corrected'] - r['regressed'])
            self.assertEqual(r['corrected'], sum(x != y and x == z for x,y,z in zip(g,b,c)))
            self.assertEqual(r['regressed'], sum(x == y and x != z for x,y,z in zip(g,b,c)))
            reverse = paired(g, c, b, labels)
            self.assertEqual(r['corrected'], reverse['regressed'])
            self.assertEqual(r['net_correct'], -reverse['net_correct'])

    def test_invalid(self):
        for g,b,c,l in [((),(),(),(0,1)), ((0,),(0,),(),(0,1)), ((0,),(),(0,),(0,1)), ((0,),(0,),(2,),(0,1))]:
            with self.assertRaises(ValueError):
                paired(g,b,c,l)
