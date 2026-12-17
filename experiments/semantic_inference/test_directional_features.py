import itertools
import unittest
from directional_features import directional_features


class DirectionalTests(unittest.TestCase):
    def test_direction(self):
        a = "bolaget reparerar bilar"
        b = "reparerar bilar"
        f = directional_features(a,b)
        self.assertEqual(f["premise_coverage"], 2/3)
        self.assertEqual(f["hypothesis_coverage"], 1)
        self.assertEqual(f["premise_only"], 1)

    def test_swap(self):
        texts = ("bil", "bil fordon", "lager", "!", "Ä", "a\u0308")
        for a,b in itertools.product(texts, repeat=2):
            f,g = directional_features(a,b), directional_features(b,a)
            self.assertEqual(f["premise_coverage"],g["hypothesis_coverage"])
            self.assertEqual(f["premise_only"],g["hypothesis_only"])
            self.assertEqual(f["jaccard"],g["jaccard"])

    def test_limits(self):
        self.assertEqual(directional_features("Ä","a\u0308")["jaccard"],1)
        self.assertEqual(directional_features("bilreparation","reparation av bilar")["jaccard"],0)
        self.assertEqual(directional_features("reparerar bilar","reparerar inte bilar")["premise_coverage"],1)
        for bad in ("", " ", None, 1):
            with self.assertRaises(ValueError):
                directional_features(bad,"bil")
