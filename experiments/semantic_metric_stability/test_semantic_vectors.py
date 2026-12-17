import unittest
import itertools
import numpy as np
from semantic_vectors import SemanticVectors

class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.v = SemanticVectors({'Örn':[1,0], 'fågel':[2,0], 'bil':[0,1], 'mot':[ -1,0]})

    def test_normalization(self):
        self.assertEqual(self.v.compare('O\u0308RN','fågel'), (1.,1.))

    def test_missing(self):
        self.assertEqual(self.v.compare('örn','unknown'), (0.,0.))
        self.assertEqual(self.v.compare('örn','bil'), (0.,1.))

    def test_negative(self):
        self.assertEqual(self.v.compare('örn','mot'), (-1.,1.))

    def test_invalid(self):
        for data in ({'a':[]},{'a':[0]},{'a':[np.nan]},{'a':[np.inf]}, {'a':[[1]]},{'a':[1],'b':[1,2]}, {'a':[1],'A':[2]}, {'':[1]}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                SemanticVectors(data)

    def test_extremes(self):
        v = SemanticVectors({'a':[1e308,1e308], 'b':[1e-320,1e-320]})
        self.assertAlmostEqual(v.compare('a','b')[0],1.)

    def test_symmetry(self):
        mentions = list(itertools.product(('örn','bil','unknown'),repeat=2))
        for a,b in itertools.product(mentions,repeat=2):
            self.assertEqual(self.v.signed(a,b),self.v.signed(b,a))

    def test_polarity(self):
        self.assertEqual(self.v.signed(('örn','bil'),('fågel','bil')), (1.,1.,1.,1.,0.,1.))
        self.assertEqual(self.v.signed(('örn','bil'),('bil','fågel')), (0.,1.,0.,1.,1.,1.))

    def test_copy(self):
        a = np.array([1.,0.])
        v = SemanticVectors({'a':a,'b':[1,0]})
        a[:] = 0
        self.assertEqual(v.compare('a','b'),(1.,1.))
