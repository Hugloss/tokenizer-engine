"""Independent frozen-baseline comparisons for explicit reusable byte matcher."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from itertools import product
import math
import random
import unittest

from tokenizer_engine.byte_matching import compile_byte_matcher
from forward import ByteMatchLattice, compile_byte_lattice, compile_state_model, score_bytes_forward


def as_old_lattice(graph):
    return ByteMatchLattice(graph.target, graph.token_ids, graph.pieces,
                            graph.edges, graph.exact_path_count, graph.edge_count)


def independent_path_count(target, vocabulary):
    """Independent tiny exhaustive path oracle, never calls matcher methods."""
    def visit(pos):
        if pos == len(target):
            return 1
        return sum(visit(pos + len(piece)) for piece in vocabulary.values()
                   if target.startswith(piece, pos))
    return visit(0)


class Equivalence(unittest.TestCase):
    def assert_same(self, text, vocab):
        index = compile_byte_matcher(vocab)
        fresh = index.match_lattice(text)
        old = compile_byte_lattice(text, vocab)
        self.assertEqual((fresh.target, fresh.token_ids, fresh.pieces,
                          fresh.edges, fresh.exact_path_count, fresh.edge_count),
                         (old.target, old.token_ids, old.pieces,
                          old.edges, old.exact_path_count, old.edge_count))
        self.assertEqual(fresh.exact_path_count, independent_path_count(fresh.target, vocab))
        for pos, expected in enumerate(old.edges):
            self.assertEqual(index.match_at(fresh.target, pos), expected)
        return fresh

    def test_all_tiny_words_and_duplicate_token_id_pieces(self):
        vocab = {-4:b'a', 100:b'a', 2:b'aa', 3:b'b', 10:b'ab', 11:b'ba'}
        for n in range(7):
            for chars in product('ab', repeat=n):
                self.assert_same(''.join(chars), vocab)

    def test_unicode_nul_emoji_and_non_utf8_aligned_pieces(self):
        cases = [('', {-1:b'\x00'}), ('å\x00🐎', {0:b'\xc3', 1:b'\xa5',
                                              2:b'\x00', 3:b'\xf0',
                                              4:b'\x9f', 5:b'\x90', 6:b'\x8e',
                                              7:b'\xc3\xa5'}),
                 ('räksmörgås', {1:b'r', 2:b'\xc3', 3:b'\xa4', 4:b'\xc3\xa4',
                                 5:b'\xc3\xb6', 6:b'k', 7:b'\xc3\xa5'})]
        for word, vocab in cases:
            with self.subTest(word=repr(word)):
                self.assert_same(word, vocab)

    def test_one_thousand_seeded_randomized_byte_cases(self):
        rng = random.Random(15015)
        pieces = tuple(bytes(chars) for count in (1, 2, 3) for chars in
                       product((0, 97, 98, 195, 165), repeat=count))
        for i in range(1000):
            vocab = {rng.randrange(-100_000, 100_000): rng.choice(pieces)
                     for _ in range(rng.randint(1, 18))}
            word = ''.join(rng.choices('abå\x00', k=rng.randrange(0, 8)))
            self.assert_same(word, vocab)

    def test_log_probability_matches_frozen_finite_state_method(self):
        vocab = {3:b'a', 2:b'aa', 1:b'a'}
        weights = {0: {1: math.log(.2), 2: math.log(.3), 3: math.log(.4), -1: math.log(.1)},
                   1: {1: math.log(.3), 2: math.log(.2), 3: math.log(.4), -1: math.log(.1)}}
        states = (0, 1)
        transitions = {(state, t): (state + (t % 2)) % 2
                       for state in states for t in vocab}
        index = compile_byte_matcher(vocab)
        for n in range(15):
            original = compile_byte_lattice('a'*n, vocab)
            matcher = as_old_lattice(index.match_lattice('a'*n))
            for lattice in (original, matcher):
                model = compile_state_model(lattice, states, 0, -1, weights, transitions)
                result = score_bytes_forward(lattice, model)
                if lattice is original:
                    reference = result
                else:
                    self.assertEqual(result, reference)

    def test_public_node_and_matcher_immutability(self):
        matcher = compile_byte_matcher({1:b'ab', 2:b'a'})
        self.assertEqual(matcher.token_ids, (1, 2))
        self.assertGreater(matcher.trie_transition_count, 0)
        with self.assertRaises((TypeError, AttributeError)):
            matcher.nodes[0].children[ord('c')] = 1
        with self.assertRaises(FrozenInstanceError):
            matcher.nodes[0].terminals = (5,)
        with self.assertRaises(FrozenInstanceError):
            matcher.pieces = ()
        self.assertEqual(matcher.match_at(b'ab', 0), ((0, 2), (1, 1)))

    def test_index_is_safe_to_share_for_parallel_readers(self):
        vocab = {i:bytes([97,98,99])*(i%3+1) for i in range(1, 100)}
        index = compile_byte_matcher(vocab)
        tasks = ['abc' * (i % 7) for i in range(32)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            actual = tuple(pool.map(index.match_lattice, tasks))
        self.assertEqual(actual, tuple(index.match_lattice(w) for w in tasks))

    def test_all_matches_match_expected_sorted_token_order(self):
        matcher = compile_byte_matcher({10:b'ab', 2:b'a', 3:b'abc', 1:b'a'})
        self.assertEqual(matcher.match_at(b'abc',0), ((0,1),(1,1),(2,3),(3,2)))
        self.assertEqual(matcher.match_at(b'abc',3), ())
        self.assertEqual(matcher.match_lattice('abc').edges[-1], ())


class Admission(unittest.TestCase):
    def test_reject_invalid_vocabulary_and_budget_types(self):
        bad = ({}, {True:b'x'}, {1:b''}, {1:'x'}, {1:bytearray(b'x')},
               {1:b'x', 'wrong':b'y'})
        for data in bad:
            with self.subTest(data=repr(data)), self.assertRaises(ValueError):
                compile_byte_matcher(data)
        for kwargs in ({'max_nodes': True}, {'max_tokens': 0},
                       {'max_piece_bytes': False}, {'max_tokens': 1},
                       {'max_nodes': 2}, {'max_piece_bytes': 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                compile_byte_matcher({1:b'abc', 2:b'd'},**kwargs)

    def test_reject_budgets_and_non_utf8_text(self):
        matcher = compile_byte_matcher({1:b'a',2:b'aa'})
        with self.assertRaisesRegex(ValueError, 'budget_exceeded'):
            matcher.match_lattice('a'*10, max_edges=2)
        with self.assertRaisesRegex(ValueError, 'budget_exceeded'):
            matcher.match_lattice('a'*10, max_bytes=2)
        with self.assertRaises(ValueError):
            matcher.match_lattice('a\ud800')
        for kwargs in ({'max_edges': False}, {'max_bytes': True},
                       {'max_edges': 0}, {'max_bytes': -2}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                matcher.match_lattice('a', **kwargs)

    def test_reject_bad_public_match_at_inputs(self):
        matcher = compile_byte_matcher({1:b'a'})
        for data,pos in ((b'a', True),(b'a', -1),(b'a', 2),('a',0),(bytearray(b'a'),0)):
            with self.subTest(data=repr(data),pos=pos), self.assertRaises((ValueError,TypeError)):
                matcher.match_at(data,pos)


if __name__ == '__main__':
    unittest.main()
