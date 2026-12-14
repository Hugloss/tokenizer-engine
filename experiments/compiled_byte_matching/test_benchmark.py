"""Freeze the synthetic workload and independently check timing arithmetic."""

import math
import unittest
from benchmark import NUM_WORDS, ROUNDS, SIZES, fixture, fingerprint, summarize_pairs
from tokenizer_engine.byte_matching import compile_byte_matcher
from forward import compile_byte_lattice


class FrozenBenchmarkTests(unittest.TestCase):
    def test_exact_generator_grid_and_input_identity(self):
        self.assertEqual(SIZES, (8, 256, 2048, 8192))
        self.assertEqual((NUM_WORDS, ROUNDS), (64, 9))
        for size in SIZES:
            vocab, words = fixture(size)
            self.assertEqual((len(vocab),len(words)), (size,64))
            self.assertEqual(vocab,fixture(size)[0])
            self.assertEqual(words,fixture(size)[1])
            self.assertEqual(len(fingerprint([(k,v.hex()) for k,v in vocab.items()])),64)
            self.assertTrue(all(24 <= len(w.encode()) <= 72 for w in words))
            self.assertEqual(len(set(words)),len(words))

    def test_summary_uses_paired_medians_and_reports_negative(self):
        pairs = [{'scan_ns':i*100+1000, 'reused_ns':i*100+1300}
                 for i in range(9)]
        value = summarize_pairs(pairs,100,8)
        self.assertEqual(value['median_scan_ns_per_64'],1400)
        self.assertEqual(value['median_reused_ns_per_64'],1700)
        self.assertIsNone(value['break_even_words'])
        self.assertLess(value['median_reused_speedup'],1)

    def test_single_workload_break_even(self):
        pairs = [{'scan_ns':2000,'reused_ns':1000} for _ in range(9)]
        value = summarize_pairs(pairs,100,256)
        self.assertEqual(value['break_even_words'],7)
        self.assertEqual(value['median_reused_speedup'],2)
        self.assertAlmostEqual(value['net_speedup_after_64_words'],2000/1100)

    def test_all_generated_words_have_exact_same_graphs(self):
        for size in (8,256):
            vocab,words = fixture(size)
            index = compile_byte_matcher(vocab)
            for word in words:
                baseline = compile_byte_lattice(word,vocab)
                candidate = index.match_lattice(word)
                self.assertEqual(baseline.edges,candidate.edges)
                self.assertEqual(baseline.exact_path_count,candidate.exact_path_count)


if __name__ == '__main__':
    unittest.main()
