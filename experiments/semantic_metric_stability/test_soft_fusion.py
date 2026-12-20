import unittest
import numpy as np
from soft_fusion import SoftCoverageFusion
from lexical_views import LexicalRelations

class SoftFusionTests(unittest.TestCase):
    def setUp(self):
        r = LexicalRelations([["resa","färd"],["musik","sång"]])
        a,b = ("resa","musik"),("färd","sång")
        self.pairs = [(a,b),(a,("färd","okänd")),(("bil","hus"),("golv","motor"))]
        self.model = SoftCoverageFusion(r).fit([(a,b),(a,b[::-1]),(a,a),(b,b[::-1])],[1,0,1,0])

    def test_weights(self):
        self.assertEqual([self.model.weight(p) for p in self.pairs],[1,.5,0])

    def test_cross_only(self):
        pair = (("resa","okänd"),("annan","färd"))
        self.assertEqual(self.model.weight(pair),.25)

    def test_interpolation(self):
        a,b = self.model.models
        p,q = a.probabilities(self.pairs),b.probabilities(self.pairs)
        np.testing.assert_allclose(self.model.probabilities(self.pairs),[q[0],(p[1]+q[1])/2,p[2]])
        self.assertEqual(self.model.probabilities(self.pairs)[2],p[2])

    def test_reversal(self):
        np.testing.assert_allclose(self.model.probabilities(self.pairs),self.model.probabilities([(b,a) for a,b in self.pairs]))

    def test_empty(self):
        self.assertEqual(self.model.probabilities([]).shape,(0,))
