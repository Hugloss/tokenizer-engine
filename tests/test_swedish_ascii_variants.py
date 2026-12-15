"""Missing-mark evidence is optional, weak, traceable and non-destructive."""
import unittest

from tokenizer_engine.spelling_variants import SpellingVariantIndex
from tokenizer_engine.swedish_initial_sound import swedish_initial_sound_keys
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from tokenizer_engine.utf8 import encode_utf8, decode_utf8


class AsciiVariantTests(unittest.TestCase):
    def make(self, forms):
        return SpellingVariantIndex(forms, key_builder=swedish_ascii_variant_keys)

    def test_prior_keys_exactly_preserved(self):
        for word in ("öhrnar", "w3xthuset", "gärna", "skjorta", "m8", "å", "foerhoer"):
            old = swedish_initial_sound_keys(word)
            self.assertEqual(swedish_ascii_variant_keys(word)[:len(old)], old)

    def test_digraphs_and_lost_marks(self):
        index = self.make(["Trädgård", "försäljning", "räksmörgås"])
        for word, target, channel in [
            ("traedgaard", "Trädgård", "ascii_digraph"),
            ("forsaljning", "försäljning", "ascii_mark_loss"),
            ("raeksmoergaas", "räksmörgås", "ascii_digraph"),
        ]:
            r = index.lookup(word)
            self.assertEqual(r.candidates[0].form, target)
            self.assertEqual(r.candidates[0].evidence[0].channel, channel)
            self.assertIsNone(r.trusted_form)

    def test_composed_trace(self):
        r = self.make(["värmeväxlare"]).lookup("waermevaexlare")
        e = r.candidates[0].evidence[0]
        self.assertIn("w_to_v", e.query_edits)
        self.assertIn("ascii_digraph:ä_to_ae", e.vocabulary_edits)

    def test_bidirectional_evidence(self):
        index = self.make(["Traedgaard"])
        r = index.lookup("trädgård")
        self.assertEqual(r.candidates[0].form, "Traedgaard")
        self.assertIsNone(r.trusted_form)

    def test_exact_collisions_preserved(self):
        index = self.make(["mala", "måla", "bara", "bära", "gatan", "gåtan"])
        for f in ("mala", "måla", "bara", "bära", "gatan", "gåtan"):
            r = index.lookup(f)
            self.assertEqual(r.trusted_form, f)
            self.assertEqual(r.candidates[0].form, f)
            self.assertGreater(r.total_candidates, 1)

    def test_ambiguity_and_truncation(self):
        r = self.make(["gårda", "gärda"]).lookup("garda", max_candidates=1)
        self.assertEqual(r.total_candidates, 2)
        self.assertTrue(r.truncated)
        self.assertIsNone(r.trusted_form)

    def test_short_numeric_mixed_and_punctuation_forms(self):
        for word in ("ål", "oel", "å42", "m8", "v3x", "trаdgard", "traed-gaard", "café", "w3xthuset"):
            self.assertEqual(swedish_ascii_variant_keys(word), swedish_initial_sound_keys(word))
        index = self.make(["Å42", "SKF-6215", "ål", "café"])
        for q in ("a42", "SKF-6216", "al", "cafe"):
            self.assertEqual(index.lookup(q).total_candidates, 0)

    def test_unicode_roundtrip(self):
        raw = "Traedgaard"
        result = self.make(["Trädgård"]).lookup(raw)
        self.assertEqual(decode_utf8(encode_utf8(result.original).ids), raw)
        self.assertNotEqual(encode_utf8(raw).ids, encode_utf8(result.candidates[0].form).ids)

    def test_old_cases_still_covered(self):
        index = self.make(["Örnar", "Växthuset", "skjorta"])
        for q, expected in (("Öhrnar", "Örnar"), ("W3xthuset", "Växthuset"),
                            ("Vexthuset", "Växthuset"), ("sjorta", "skjorta")):
            self.assertEqual(index.lookup(q).candidates[0].form, expected)
