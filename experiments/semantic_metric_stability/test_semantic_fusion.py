import itertools
import unittest
import numpy as np
from fusion import Fusion
from semantic_fusion import SemanticFusion
from semantic_vectors import SemanticVectors
from lexical_views import LexicalRelations

class SemanticFusionTests(unittest.TestCase):
    def setUp(self):
        self.r = LexicalRelations([["resa","färd"],["musik","sång"]])
        self.v = SemanticVectors({"resa":[1,0],"färd":[1,0],"musik":[0,1],"sång":[0,1]})
        a,b = ("resa","musik"),("färd","sång")
        self.x = [(a,b),(a,b[::-1]),(a,a),(b,b[::-1])]
        self.y = [1,0,1,0]

    def test_all_views(self):
        widths = {"character":9,"lexical":6,"semantic":6}
        for n in range(1,4):
            for views in itertools.combinations(widths,n):
                with self.subTest(views=views):
                    m = SemanticFusion(self.r,self.v,views).fit(self.x,self.y)
                    self.assertEqual(m.transform(self.x).shape,(4,sum(widths[v] for v in views)))
                    p = m.probabilities(self.x)
                    self.assertTrue(np.isfinite(p).all())
                    self.assertTrue(((p>=0)&(p<=1)).all())
                    np.testing.assert_allclose(p,m.probabilities([(b,a) for a,b in self.x]),rtol=0,atol=1e-12)
                    np.testing.assert_array_equal(p,SemanticFusion(self.r,self.v,views).fit(self.x,self.y).probabilities(self.x))
                    self.assertEqual(m.probabilities([]).shape,(0,))

    def test_baseline_parity(self):
        for views in (("character",),("lexical",),("character","lexical")):
            old = Fusion(self.r,views).fit(self.x,self.y)
            new = SemanticFusion(self.r,self.v,views).fit(self.x,self.y)
            np.testing.assert_array_equal(old.transform(self.x),new.transform(self.x))
            np.testing.assert_array_equal(old.probabilities(self.x),new.probabilities(self.x))

    def test_invalid_configuration(self):
        for views in ((),("bad",),("semantic","semantic")):
            with self.assertRaises(ValueError):
                SemanticFusion(self.r,self.v,views)
        with self.assertRaises(ValueError):
            SemanticFusion(self.r,None)
        with self.assertRaises(ValueError):
            SemanticFusion(None,self.v,("lexical",))

    def test_missing_evidence(self):
        m = SemanticFusion(None,self.v,("semantic",))
        np.testing.assert_array_equal(m.transform([(("x","y"),("z","w"))]),np.zeros((1,6)))

    def test_nonfinite_evidence(self):
        class Invalid:
            def signed(self,a,b):
                return [float("nan")]*6
        with self.assertRaises(ValueError):
            SemanticFusion(None,Invalid(),("semantic",)).transform(self.x)
