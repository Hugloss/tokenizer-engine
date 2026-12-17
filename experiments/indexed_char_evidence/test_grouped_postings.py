import random
import unittest
from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence
from grouped_postings import compile_grouped_postings


class GroupedPostingsTests(unittest.TestCase):
    def test_equivalence(self):
        rng = random.Random(185)
        for fold in (True, False):
            for unique in (1, 10, 100):
                pool = ["".join(rng.choices("abÖöM12", k=12))
                        for _ in range(unique)]
                docs = [pool[i % unique] for i in range(100)] + ["!!!"]
                profile = compile_char_evidence(docs, fold_case=fold)
                grouped = compile_grouped_postings(profile)
                indexed = compile_indexed_char_evidence(profile)
                for text in pool[:20] + ["", "未知", "M12", "m12"]:
                    query = profile.prepare(text)
                    result = grouped.compare(query)
                    expected = indexed.prepare_comparison(query)
                    self.assertEqual(result.scores, profile.cosines(query))
                    self.assertEqual(result.scores, expected.scores)
                    self.assertEqual(result.matching_documents, expected.matching_documents)

    def test_profile_and_budget(self):
        a = compile_char_evidence(["lager"] * 10)
        b = compile_char_evidence(["lager"] * 10)
        index = compile_grouped_postings(a)
        self.assertEqual(len(index.groups), 1)
        with self.assertRaises(ValueError):
            index.compare(b.prepare("lager"))
        with self.assertRaises(ValueError):
            compile_grouped_postings(a, max_postings=1)
        with self.assertRaises(ValueError):
            compile_grouped_postings(a, max_postings=True)


if __name__ == "__main__":
    unittest.main()
