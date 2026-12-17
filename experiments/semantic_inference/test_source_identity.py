import itertools
import unittest
from source_identity import pair_digest, audit_overlap


class SourceIdentityTests(unittest.TestCase):
    def test_unicode_and_direction(self):
        self.assertEqual(pair_digest("a\u0308", "bil"), pair_digest("ä", "bil"))
        self.assertNotEqual(pair_digest("ä", "bil"), pair_digest("bil", "ä"))
        self.assertNotEqual(pair_digest("ab", "c"), pair_digest("a", "bc"))

    def test_overlap_order(self):
        splits = {"train": [("a","b"),("a","b"),("x","x")],
                  "dev": [("b","a"),("x","x")],
                  "test": [("a","b"),("x","x")]}
        for order in itertools.permutations(splits):
            self.assertEqual(audit_overlap({k:splits[k] for k in order}),
                             {"exact":4,"reversed":2})

    def test_invalid(self):
        for bad in ("", " ", None, 1):
            with self.assertRaises(ValueError):
                pair_digest(bad, "bil")
        with self.assertRaises(ValueError):
            audit_overlap({"unknown":[]})
