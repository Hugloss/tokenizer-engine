"""Guard feature contracts across the shared primitive refactor."""
import unittest
from directional_features import directional_features
from order_features import order_features
from frequency_features import frequency_features
from compound_features import component_features


class CompatibilityTests(unittest.TestCase):
    def test_surface_contracts(self):
        p,h = "Ä bil bil", "a\u0308 bil"
        self.assertEqual(directional_features(p,h), {
            "premise_coverage":1.0,"hypothesis_coverage":1.0,"jaccard":1.0,
            "premise_only":0,"hypothesis_only":0})
        self.assertEqual(order_features(p,h), {
            "ordered_equal":0,"premise_bigram_coverage":0.5,
            "hypothesis_bigram_coverage":1.0,"bigram_jaccard":0.5})
        self.assertEqual(frequency_features(p,h), {
            "premise_frequency_coverage":2/3,
            "hypothesis_frequency_coverage":1.0,"frequency_jaccard":2/3})

    def test_validation(self):
        for fn in (directional_features,order_features,frequency_features):
            for bad in (None,1,""," "):
                for args in ((bad,"bil"),("bil",bad)):
                    with self.subTest(fn=fn.__name__,args=args):
                        with self.assertRaises(ValueError):
                            fn(*args)

    def test_component_identity(self):
        self.assertEqual(component_features(("Ä","bil","bil"),("ä","bil")), (1/3,1/2,1/4))
        for bad in (None,"bil",["bil"],("",),(1,)):
            for args in ((bad,()),((),bad)):
                with self.assertRaises(ValueError):
                    component_features(*args)

    def test_empty_evidence(self):
        for fn in (directional_features,order_features,frequency_features):
            self.assertTrue(all(v == 0 for v in fn("!","?").values()))
        self.assertEqual(component_features((),()),(0,0,0))
