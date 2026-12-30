"""Fictional morphology sources only, no publisher rows or acquisition."""
from hashlib import sha256
import unittest

from experiments.morphology_source_preflight import Original, source_preflight


def pin(text):
    raw = text.encode("utf-8")
    return Original(raw, sha256(raw).hexdigest())


class SourcePreflightTests(unittest.TestCase):
    def setUp(self):
        self.inf = pin("aaa\taaab\tN;SG\naaa\taaab\tN;SG\naaa\taaab\tN;PL\nbbb\tbbbc\tN;SG\nccc\taaab\tN;SG\n")
        self.der = pin("aaa\tdddd\tN\tJ\td\tsuffix\nccc\tdddd\tN\tJ\td\tsuffix\nxxx\tyyy\tV\tN\ty\tprefix\n")
        self.sup = pin("AAA\tDDDD\tN:ADJ\td\nwww\tvvv\tN:N\tv\n")

    def test_denominators_and_relation_overlap(self):
        result = source_preflight(inflections=self.inf, derivations=self.der, supplemental=self.sup)
        self.assertEqual(result["inflection"], {
            "physical_rows": 5, "unique_rows": 4, "fields": 3, "forms": 2, "lemmas": 3,
            "single_annotation_surfaces": 1, "ambiguous_surfaces": 1,
            "multiple_lemma_surfaces": 1})
        self.assertEqual(result["derivation"]["multiple_relation_targets"], 1)
        self.assertEqual(result["derivation_overlap"], {
            "selected_pairs": 3, "supplemental_pairs": 2, "shared_pairs": 1,
            "selected_only": 2, "supplemental_only": 1})
        self.assertEqual(result["lexical_family_diagnostic"], {
            "nodes": 10, "components": 4, "largest_components": [4, 2, 2, 2]})
        self.assertFalse(result["scoring_performed"])
        self.assertFalse(result["holdout_verified"])
        self.assertNotIn("aaab", repr(result))
        self.assertNotIn("aaab", repr(self.inf))

    def test_optional_supplement_does_not_invent_overlap(self):
        result = source_preflight(inflections=self.inf, derivations=self.der)
        self.assertNotIn("derivation_overlap", result)
        self.assertEqual(result["lexical_family_diagnostic"]["components"], 3)

    def test_invalid_or_drifted_source_refused(self):
        for bad in (Original(self.inf.raw, "0" * 64), pin("a\tb\n"), pin("a\t\tN\n"),
                    Original(b"\xff", sha256(b"\xff").hexdigest())):
            with self.subTest(case=type(bad).__name__), self.assertRaises(ValueError):
                source_preflight(inflections=bad, derivations=self.der)
        with self.assertRaisesRegex(ValueError, "relation kind"):
            source_preflight(inflections=self.inf, derivations=pin("a\tb\tN\tN\tc\tother\n"))

    def test_order_does_not_change_aggregate(self):
        first = source_preflight(inflections=self.inf, derivations=self.der, supplemental=self.sup)
        def reversed_pin(original):
            return pin("\n".join(reversed(original.raw.decode().splitlines())) + "\n")
        second = source_preflight(inflections=reversed_pin(self.inf),
                                  derivations=reversed_pin(self.der),
                                  supplemental=reversed_pin(self.sup))
        self.assertEqual(first, second)

    def test_canonically_equivalent_edge_spellings_group_without_gold_claim(self):
        result = source_preflight(
            inflections=pin("aa\taa\tN\n"),
            derivations=pin("å\tbb\tN\tN\tb\tsuffix\n"),
            supplemental=pin("A\u030a\tBB\tN:N\tb\n"))
        self.assertEqual(result["derivation_overlap"]["shared_pairs"], 1)
        self.assertFalse(result["holdout_verified"])


if __name__ == "__main__":
    unittest.main()
