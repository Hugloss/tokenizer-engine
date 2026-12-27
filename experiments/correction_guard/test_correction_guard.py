"""E2 correction-guard tests on authored fixtures only."""
from pathlib import Path
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from tokenizer_engine.correction import correct_text, correct_word
from experiments.correction_guard.cases import ALIASES, VOCABULARY
from tokenizer_engine.spelling_variants import SpellingVariantIndex, swedish_variant_keys


def _index():
    return SpellingVariantIndex(VOCABULARY, reviewed_aliases=ALIASES,
                                key_builder=swedish_variant_keys)


class CorrectionGuardTest(unittest.TestCase):
    def test_reviewed_alias_corrects(self):
        decision = correct_word(_index(), "Reservdelshallen")
        self.assertTrue(decision.changed)
        self.assertEqual(decision.corrected, "Reservdelsverkstad")
        self.assertEqual(decision.reason, "reviewed_alias")

    def test_normalized_case_variant_corrects(self):
        decision = correct_word(_index(), "ÖRNAR")
        self.assertTrue(decision.changed)
        self.assertEqual(decision.corrected, "Örnar")

    def test_heuristic_only_abstains(self):
        for query in ("Öhrnar", "hvem", "wagn"):
            decision = correct_word(_index(), query)
            self.assertFalse(decision.changed, query)
            self.assertEqual(decision.reason, "abstain")

    def test_exact_homophones_never_change(self):
        for word in ("hjul", "jul", "verk", "värk"):
            self.assertFalse(correct_word(_index(), word).changed, word)

    def test_protected_and_unicode(self):
        index = _index()
        self.assertEqual(correct_text(index, "O\u0308rnar Grönhus_special"), "Örnar Grönhuset")
        self.assertEqual(correct_text(index, "x" * 150), "x" * 150)
        for token in ("m8", "ÖRNAR@example.invalid", "https://example.invalid/ÖRNAR"):
            self.assertFalse(correct_word(index, token).changed)
            self.assertEqual(correct_text(index, token), token)

    def test_metric_survives_shifted_offsets(self):
        from experiments.correction_guard.benchmark import preserved_identifiers, run
        self.assertEqual(preserved_identifiers(_index(), "Reservdelshallen SKF-6205"), (1, 1))
        self.assertTrue(run()["followup_guard_pass"])

    def test_text_preserves_identifiers(self):
        text = "Beställ SKF-6205 för Växthuset."
        self.assertEqual(correct_text(_index(), text), text)
        text = "Reservdelshallen levererade SKF-6205."
        corrected = correct_text(_index(), text)
        self.assertIn("SKF-6205", corrected)
        self.assertIn("Reservdelsverkstad", corrected)

    def test_receipt_replays(self):
        from experiments.correction_guard.benchmark import run
        path = Path(__file__).with_name("receipt_E2.json")
        self.assertEqual(run(), json.loads(path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
