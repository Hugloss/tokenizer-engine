import itertools
import unittest
from fractions import Fraction
from metrics import evaluate

class MetricsTests(unittest.TestCase):
    def test_exhaustive(self):
        labels = (0,1,2)
        seq = list(itertools.product(labels, repeat=3))
        for a,b in itertools.product(seq, repeat=2):
            pool = a+b
            expected = Fraction(sum(x!=y for i,x in enumerate(pool) for j,y in enumerate(pool) if i!=j),30)
            observed = Fraction(sum(x!=y for x,y in zip(a,b)),3)
            oracle = None if not expected else 1-observed/expected
            self.assertEqual(evaluate(a,b,labels)['alpha'],oracle)
            self.assertEqual(evaluate(a,b,labels),evaluate(b,a,labels))
            for p in itertools.permutations(labels):
                self.assertEqual(evaluate(a,b,labels),evaluate(tuple(p[x] for x in a),tuple(p[x] for x in b),labels))
    def test_invalid(self):
        for a,b,l in [((),(),(0,1)),((0,),(0,1),(0,1)),((2,),(0,),(0,1)),((0,),(0,),(0,0))]:
            with self.assertRaises(ValueError): evaluate(a,b,l)
    def test_undefined(self):
        self.assertIsNone(evaluate([0],[0],[0,1])['alpha'])
if __name__ == '__main__': unittest.main()
