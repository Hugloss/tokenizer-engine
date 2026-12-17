import unittest
import numpy as np
from fusion import Fusion
from lexical_views import LexicalRelations

class FusionTests(unittest.TestCase):
    def setUp(self):
        self.relations = LexicalRelations([["resa","färd"],["musik","sång"]])
        a,b = ("resa","musik"),("färd","sång")
        self.pairs = [(a,b),(a,b[::-1]),(a,a),(b,b[::-1])]
        self.labels = [1,0,1,0]

    def test_views(self):
        for views,width in [(("character",),9),(("lexical",),6),(("character","lexical"),15)]:
            model = Fusion(self.relations,views)
            self.assertEqual(model.transform(self.pairs).shape,(4,width))
            model.fit(self.pairs,self.labels)
            np.testing.assert_allclose(model.probabilities(self.pairs),model.probabilities([(b,a) for a,b in self.pairs]))

    def test_unknown(self):
        model = Fusion(self.relations,("lexical",))
        np.testing.assert_array_equal(model.transform([(("okänd","annan"),("ny","sak"))]),np.zeros((1,6)))

    def test_invalid_views(self):
        for views in [(),("unknown",),("character","character")]:
            with self.assertRaises(ValueError): Fusion(self.relations,views)

    def test_unfitted(self):
        with self.assertRaises(ValueError): Fusion(self.relations).probabilities(self.pairs)

    def test_empty(self):
        model = Fusion(self.relations).fit(self.pairs,self.labels)
        self.assertEqual(model.probabilities([]).shape,(0,))
