import unittest
from lexical_primitives import surface_tokens, multiset_coverage
from frequency_features import frequency_features
from compound_features import component_features


class SeparationTests(unittest.TestCase):
    def test_surface_normalization(self):
        self.assertEqual(surface_tokens("Ä a\u0308 BIL bil"), ("ä","ä","bil","bil"))
        self.assertEqual(surface_tokens("!"), ())
        for bad in ("", " ", None, 1):
            with self.assertRaises(ValueError):
                surface_tokens(bad)

    def test_components_not_silently_normalized(self):
        self.assertEqual(component_features(("Ä",), ("ä",)), (0,0,0))
        self.assertEqual(frequency_features("Ä","ä")["frequency_jaccard"], 1)

    def test_generic_multiplicity(self):
        self.assertEqual(multiset_coverage(("a","a"), ("a",)), (.5,1,.5))
        self.assertEqual(multiset_coverage((), ()), (0,0,0))
