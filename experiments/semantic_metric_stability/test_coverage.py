import unittest
import numpy as np
from coverage_fusion import CoverageFusion
from lexical_views import LexicalRelations

class CoverageTests(unittest.TestCase):
    def setUp(self):
        r = LexicalRelations([["resa","färd"],["musik","sång"]])
        a,b = ("resa","musik"),("färd","sång")
        self.known = (a,b)
        self.partial = (a,("färd","okänd"))
        self.unknown = (("bil","golv"),("motor","hus"))
        self.model = CoverageFusion(r).fit([self.known,(a,b[::-1]),(a,a),(b,b[::-1])],[1,0,1,0])

    def test_routes(self):
        self.assertTrue(self.model.covered(self.known))
        self.assertFalse(self.model.covered(self.partial))
        self.assertFalse(self.model.covered(self.unknown))

    def test_exact_fallback(self):
        pairs = [self.partial,self.unknown]
        np.testing.assert_array_equal(self.model.probabilities(pairs),self.model.models[0].probabilities(pairs))

    def test_mixed(self):
        pairs = [self.unknown,self.known,self.partial]
        expected = self.model.models[0].probabilities(pairs)
        expected[1] = self.model.models[1].probabilities([self.known])[0]
        np.testing.assert_array_equal(self.model.probabilities(pairs),expected)

    def test_reversal(self):
        pairs = [self.known,self.partial,self.unknown]
        np.testing.assert_allclose(self.model.probabilities(pairs),self.model.probabilities([(b,a) for a,b in pairs]))

    def test_empty(self):
        self.assertEqual(self.model.probabilities([]).shape,(0,))
