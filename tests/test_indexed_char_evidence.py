import pickle
import random
import unittest

from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence


class IndexedCharEvidenceTests(unittest.TestCase):
    def test_exact_scores(self):
        for fold in (False, True):
            profile = compile_char_evidence(
                ["kullager", "oljefilter", "Öhrnar", "Örnar", "M12", "m12", "!!!"],
                fold_case=fold,
            )
            index = compile_indexed_char_evidence(profile)
            for text in ("", "!!!", "未知", "ÖRNAR", "M12", "kullager oljefilter"):
                query = profile.prepare(text)
                result = index.prepare_comparison(query)
                self.assertEqual(result.scores, profile.cosines(query))
                self.assertEqual(result.matching_documents, tuple(
                    i for i in range(profile.documents) if profile.shared_grams(query, i)
                ))

    def test_randomized_equivalence(self):
        rng = random.Random(183)
        for alphabet in ("ab", "abcdefghijklmnopqrstuvxyzåäö"):
            def word():
                return "".join(rng.choices(alphabet, k=rng.randint(1, 20)))
            profile = compile_char_evidence([word() for _ in range(80)])
            index = compile_indexed_char_evidence(profile)
            for _ in range(100):
                query = profile.prepare(word())
                self.assertEqual(index.prepare_comparison(query).scores,
                                 profile.cosines(query))

    def test_profile_identity(self):
        first = compile_char_evidence(["lager"])
        second = compile_char_evidence(["lager"])
        with self.assertRaises(ValueError):
            compile_indexed_char_evidence(first).prepare_comparison(second.prepare("lager"))

    def test_budget(self):
        profile = compile_char_evidence(["lager"])
        with self.assertRaises(ValueError):
            compile_indexed_char_evidence(profile, max_postings=1)
        with self.assertRaises(ValueError):
            compile_indexed_char_evidence(profile, max_postings=True)

    def test_privacy_and_reuse(self):
        profile = compile_char_evidence(["privatord"])
        index = compile_indexed_char_evidence(profile)
        query = profile.prepare("privatord")
        result = index.prepare_comparison(query)
        # A second lookup must neither inherit matches nor overwrite the first.
        miss = index.prepare_comparison(profile.prepare("!!!"))
        self.assertEqual(miss.matching_documents, ())
        self.assertEqual(miss.scores, (0.0,))
        self.assertEqual(result.matching_documents, (0,))
        self.assertEqual(result.scores, profile.cosines(query))
        self.assertEqual(index.prepare_comparison(query), result)
        for obj in (index, result):
            self.assertNotIn("privatord", repr(obj))
            with self.assertRaises(TypeError):
                pickle.dumps(obj)


if __name__ == "__main__":
    unittest.main()
