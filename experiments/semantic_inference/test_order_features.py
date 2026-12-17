import itertools
import unittest
from order_features import order_features
from directional_features import directional_features


class OrderTests(unittest.TestCase):
    def test_role_reversal(self):
        p = "hunden jagar katten"
        h = "katten jagar hunden"
        self.assertEqual(directional_features(p,p), directional_features(p,h))
        self.assertEqual(order_features(p,p)["bigram_jaccard"], 1)
        self.assertEqual(order_features(p,h)["bigram_jaccard"], 0)

    def test_swap(self):
        texts = ("bil", "bil fordon", "fordon bil", "!", "Ä bil", "a\u0308 bil")
        for p,h in itertools.product(texts, repeat=2):
            a,b = order_features(p,h),order_features(h,p)
            self.assertEqual(a["premise_bigram_coverage"], b["hypothesis_bigram_coverage"])
            self.assertEqual(a["bigram_jaccard"], b["bigram_jaccard"])
            self.assertEqual(a["ordered_equal"], b["ordered_equal"])

    def test_limits(self):
        self.assertEqual(order_features("Ä bil","a\u0308 bil")["ordered_equal"],1)
        self.assertEqual(order_features("idag reparerar bolaget bilar","bolaget reparerar bilar idag")["ordered_equal"],0)
        self.assertEqual(order_features("!","!")["ordered_equal"],0)
        for bad in ("", " ", None, 1):
            with self.assertRaises(ValueError):
                order_features(bad,"bil")
