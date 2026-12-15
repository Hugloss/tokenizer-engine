import unittest

from tokenizer_engine.spelling_variants import SpellingVariantIndex, swedish_variant_keys
from tokenizer_engine.swedish_initial_sound import swedish_initial_sound_keys


class InitialSoundTests(unittest.TestCase):
    def make(self, forms):
        return SpellingVariantIndex(forms, key_builder=swedish_initial_sound_keys)

    def test_composes_unchanged_prior_keys(self):
        for word in ("öhrnar", "w3xthuset", "gärna", "skjorta", "köket", "m8", "å"):
            old = swedish_variant_keys(word)
            self.assertEqual(swedish_initial_sound_keys(word)[:len(old)], old)

    def test_sound_groups_are_distinct(self):
        index = self.make(["skäl", "kära", "hjärna", "tjära"])
        self.assertEqual({c.form for c in index.lookup("schäl").candidates}, {"skäl"})
        self.assertEqual({c.form for c in index.lookup("kjära").candidates}, {"kära", "tjära"})
        self.assertEqual({c.form for c in index.lookup("järna").candidates}, {"hjärna"})

    def test_source_trace(self):
        r = self.make(["skjorta"]).lookup("sjorta")
        e = r.candidates[0].evidence[0]
        self.assertEqual(e.channel, "initial_sound")
        self.assertEqual(e.query_edits, ("initial_sj_as_SJ",))
        self.assertEqual(e.vocabulary_edits, ("initial_skj_as_SJ",))
        self.assertIsNone(r.trusted_form)

    def test_soft_vowel_conditions(self):
        self.assertEqual(self.make(["golf"]).lookup("jolf").total_candidates, 0)
        self.assertEqual(self.make(["kabel"]).lookup("tjabel").total_candidates, 0)
        self.assertEqual(self.make(["skor"]).lookup("sjor").total_candidates, 0)
        for q, target in [("jissa", "gissa"), ("tjöpa", "köpa"), ("sjöld", "sköld")]:
            self.assertEqual(self.make([target]).lookup(q).candidates[0].form, target)

    def test_multiple_candidates_are_never_trusted(self):
        r = self.make(["själ", "skäl", "stjäl"]).lookup("schäl", max_candidates=1)
        self.assertEqual(r.total_candidates, 3)
        self.assertTrue(r.truncated)
        self.assertIsNone(r.trusted_form)

    def test_distinct_homophones_keep_identity(self):
        forms = ["gärna", "hjärna", "själ", "skäl", "stjäl", "kära", "tjära"]
        i = self.make(forms)
        for word in forms:
            r = i.lookup(word)
            self.assertEqual(r.trusted_form, word)
            self.assertEqual(r.candidates[0].form, word)
            self.assertGreater(r.total_candidates, 1)

    def test_noninitial_and_loan_prefix_outside_channel(self):
        self.assertEqual(self.make(["garage"]).lookup("garasch").total_candidates, 0)
        self.assertEqual(self.make(["station"]).lookup("stasjon").total_candidates, 0)
        self.assertEqual(self.make(["skjorta"]).lookup("chorta").total_candidates, 0)

    def test_mixed_tokens_no_new_sound_key(self):
        for word in ("skf-6210", "k24", "g3", "tj42", "sj4l", "sјäl", "w3xthuset"):
            self.assertEqual(swedish_initial_sound_keys(word), swedish_variant_keys(word))
