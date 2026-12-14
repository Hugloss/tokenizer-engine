"""Frozen EXP018 synthetic fixture identities, paired arithmetic and safeguards."""

import unittest
from benchmark import ARMS, WORDS, ROUNDS, K_VALUES, fixture, frozen_digest, compare_summary
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


class FrozenBenchmarkTests(unittest.TestCase):
    def test_exact_frozen_grid_and_repeated_deterministic_identity(self):
        self.assertEqual(ARMS, ('sparse_swedish_style', 'medium_ab', 'dense_ties'))
        self.assertEqual((WORDS, ROUNDS, K_VALUES), (64, 9, (1, 3, 8)))
        for arm in ARMS:
            with self.subTest(arm=arm):
                lexicon, words = fixture(arm)
                self.assertEqual(len(words), 64)
                self.assertEqual((lexicon, words), fixture(arm))
                self.assertEqual(len(frozen_digest(words)), 64)
                self.assertTrue(all(6 <= len(w.encode('utf-8')) <= 44 for w in words))
                self.assertEqual(len(lexicon), len(set(lexicon)))

    def test_negative_summary_reports_exact_regression(self):
        pairs = [{'legacy_ns': 1000+i*100, 'new_ns': 1400+i*100,
                  'reused_slice_ns': 100+i} for i in range(9)]
        summary=compare_summary(pairs)
        self.assertTrue(summary['new_is_slower'])
        self.assertEqual((summary['legacy_median_ns_per_64'],
                          summary['new_median_ns_per_64'],
                          summary['reused_slice_median_ns_per_64']), (1400, 1800, 104))
        self.assertAlmostEqual(summary['new_relative_speed'], 1400/1800)

    def test_positive_summary_is_not_a_linguistic_score(self):
        pairs=[{'legacy_ns': 2500, 'new_ns': 500, 'reused_slice_ns': 30}
               for _ in range(9)]
        summary=compare_summary(pairs)
        self.assertFalse(summary['new_is_slower'])
        self.assertEqual(summary['new_relative_speed'], 5.0)
        self.assertEqual(summary['reused_slice_median_ns_per_64'], 30)

    def test_frozen_sparse_words_remain_reversible(self):
        vocab, words=fixture('sparse_swedish_style')
        tokenizer=CompoundTokenizer(vocab,max_parts=8,max_word_length=128)
        for word in words:
            self.assertTrue(all(rank.analysis.verify_round_trip()
                                for rank in compile_stable_compound_rank(tokenizer,word).ranked))


if __name__ == '__main__':
    unittest.main()
