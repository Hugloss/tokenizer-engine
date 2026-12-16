import unittest
import numpy as np
from features import normalize, grams, cosine, symmetric_pair, signed_similarity

class EvidenceTests(unittest.TestCase):
    def test_unicode(self):
        self.assertEqual(normalize('O\u0308RNAR'), 'örnar')
    def test_pair_reversal(self):
        np.testing.assert_array_equal(symmetric_pair([1,2],[3,4]), symmetric_pair([3,4],[1,2]))
    def test_bad_vectors(self):
        for a,b in [([1],[1,2]), ([float('nan')],[1]), ([[1]],[[1]])]:
            with self.assertRaises(ValueError): symmetric_pair(a,b)
    def test_role_reversal(self):
        a=('resa','renovering'); b=('bil','golv')
        np.testing.assert_allclose(signed_similarity(a,b),signed_similarity(b,a))
    def test_role_swap_distinguished(self):
        a=('resa','renovering')
        self.assertFalse(np.allclose(signed_similarity(a,a),signed_similarity(a,a[::-1])))
    def test_empty_grams(self):
        self.assertEqual(cosine(grams('',3),grams('',3)),0)
    def test_invalid_n(self):
        with self.assertRaises(ValueError): grams('a',0)

if __name__ == '__main__': unittest.main()
