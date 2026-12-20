import unittest
import numpy as np
from classifier import fit, probabilities, design_matrix


class ClassifierTests(unittest.TestCase):
    def setUp(self):
        a = ("resa", "golv")
        b = ("musik", "bil")
        self.pairs = [(a,a), (b,b), (a,a[::-1]), (b,b[::-1])]
        self.labels = [1,1,0,0]

    def test_determinism(self):
        a = fit(self.pairs,self.labels)
        b = fit(self.pairs,self.labels)
        np.testing.assert_array_equal(probabilities(a,self.pairs), probabilities(b,self.pairs))

    def test_reversal(self):
        model = fit(self.pairs,self.labels)
        np.testing.assert_allclose(probabilities(model,self.pairs),
            probabilities(model,[(b,a) for a,b in self.pairs]))

    def test_training_sanity(self):
        p = probabilities(fit(self.pairs,self.labels),self.pairs)
        self.assertTrue(np.all(p[:2] > p[2:]))

    def test_inverse_strength(self):
        weak = fit(self.pairs, self.labels, regularization=5.0)
        strong = fit(self.pairs, self.labels, regularization=0.2)
        self.assertGreater(probabilities(weak, self.pairs)[0],
                           probabilities(strong, self.pairs)[0])

    def test_invalid_labels(self):
        with self.assertRaises(ValueError):
            fit(self.pairs,[1,1,1,1])

    def test_empty(self):
        self.assertEqual(design_matrix([]).shape,(0,9))
        self.assertEqual(probabilities(fit(self.pairs,self.labels),[]).shape,(0,))

if __name__ == "__main__":
    unittest.main()
