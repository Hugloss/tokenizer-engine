import unittest
import numpy as np
from dropout_fusion import DropoutFusion, augmented_rows, masked_lexical
from lexical_views import LexicalRelations

class DropoutTests(unittest.TestCase):
    def setUp(self):
        self.r = LexicalRelations([["resa","färd"],["musik","sång"]])
        self.a,self.b = ("resa","musik"),("färd","sång")

    def test_endpoints(self):
        rows = list(augmented_rows(self.r,(self.a,self.b)))
        self.assertEqual(len(rows),16)
        np.testing.assert_array_equal(rows[0][9:],self.r.signed(self.a,self.b))
        np.testing.assert_array_equal(rows[-1][9:],np.zeros(6))

    def test_repeated_word_masks(self):
        rows = list(augmented_rows(self.r,(self.a,self.a)))
        self.assertEqual(len(rows),4)
        self.assertEqual(masked_lexical(self.r,(self.a,self.a),{"resa"})[1],0)

    def test_reversal(self):
        a,b = self.a,self.b
        np.testing.assert_allclose(list(augmented_rows(self.r,(a,b))),list(augmented_rows(self.r,(b,a))))

    def test_fit_replay(self):
        a,b = self.a,self.b
        pairs = [(a,b),(a,b[::-1]),(a,a),(b,b[::-1])]
        labels = [1,0,1,0]
        m = DropoutFusion(self.r).fit(pairs,labels)
        n = DropoutFusion(self.r).fit(pairs,labels)
        np.testing.assert_array_equal(m.probabilities(pairs),n.probabilities(pairs))
        np.testing.assert_allclose(m.probabilities(pairs),m.probabilities([(b,a) for a,b in pairs]))
