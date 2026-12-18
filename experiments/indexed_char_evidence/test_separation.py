import unittest
from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence
from grouped_postings import compile_grouped_postings
from scoring_candidates import hoisted
from strategy_evidence import posting_work, PostingWork


class SeparationTests(unittest.TestCase):
    def test_counts_and_scores(self):
        profile = compile_char_evidence(["ab", "ab", "ac", "!"], gram_sizes=(1,))
        indexed = compile_indexed_char_evidence(profile)
        grouped = compile_grouped_postings(profile)
        for text, expected in (("ab", PostingWork(8, 5, 3)),
                               ("!", PostingWork(0, 0, 0)),
                               ("z", PostingWork(3, 2, 1))):
            query = profile.prepare(text)
            self.assertEqual(posting_work(indexed, grouped, query), expected)
            result = hoisted(indexed, query)
            self.assertEqual(result, indexed.prepare_comparison(query))
            self.assertEqual(result, grouped.compare(query))
            self.assertEqual(result.scores, profile.cosines(query))

    def test_profile_isolation(self):
        a = compile_char_evidence(["ab"])
        b = compile_char_evidence(["ab"])
        indexed = compile_indexed_char_evidence(a)
        grouped = compile_grouped_postings(a)
        with self.assertRaises(ValueError):
            posting_work(indexed, compile_grouped_postings(b), a.prepare("ab"))
        with self.assertRaises(ValueError):
            posting_work(indexed, grouped, b.prepare("ab"))
        with self.assertRaises(ValueError):
            hoisted(indexed, b.prepare("ab"))


if __name__ == "__main__":
    unittest.main()
