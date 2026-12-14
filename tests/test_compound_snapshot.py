"""EXP016: frozen full-width ranking and single-source-scan reuse."""

from dataclasses import FrozenInstanceError
import hashlib
import sys
import unittest
from pathlib import Path

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import CompoundSnapshot, prepare_compound


class CountingTokenizer(CompoundTokenizer):
    def __init__(self, lexicon, **kwargs):
        super().__init__(lexicon, **kwargs)
        self.analyze_calls = 0

    def analyze(self, word, *, top_k=1):
        self.analyze_calls += 1
        return super().analyze(word, top_k=top_k)


class CompoundSnapshotTests(unittest.TestCase):
    def test_derivation_once_and_stable_slices(self):
        t = CountingTokenizer({'skog': 20, 'skogs': 5, 'väg': 20})
        prepared = prepare_compound(t, 'skogsväg')
        self.assertIsInstance(prepared, CompoundSnapshot)
        self.assertEqual(t.analyze_calls, 1)
        original = prepared.decision
        self.assertEqual(prepared.analyses, original.alternatives)
        for k in (1, 2, 3, 8, 16):
            decision = prepared.decision_top_k(k)
            self.assertEqual(decision.alternatives, original.alternatives[:k])
            self.assertEqual(prepared.analysis_top_k(k), original.alternatives[:k])
            self.assertIs(decision.safe, original.safe)
            self.assertIs(decision.suggested, original.suggested)
            self.assertIs(decision.competing_compound, original.competing_compound)
            self.assertEqual(decision.abstained, original.abstained)
            self.assertEqual(decision.reason, original.reason)
        self.assertEqual(t.analyze_calls, 1)
        self.assertEqual(prepared.word_sha256, hashlib.sha256(b'skogsv\xc3\xa4g').hexdigest())

    def test_full_fixture_exact_bytes_and_no_changes_to_historical_rankings(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'compound_lattice'))
        try:
            from fixture import make_fixture
        finally:
            sys.path.pop(0)
        lexicon, cohorts = make_fixture()
        tokenizer = CompoundTokenizer(lexicon)
        total = 0
        for rows in cohorts.values():
            for row in rows:
                prepared = prepare_compound(tokenizer, row.word)
                original = tokenizer.decide(row.word, top_k=16)
                self.assertEqual(prepared.decision, original)
                for k in (1, 3, 8, 16):
                    self.assertEqual(prepared.decision_top_k(k).alternatives,
                                     original.alternatives[:k])
                self.assertTrue(all(x.verify_round_trip() for x in prepared.analyses))
                total += 1
        self.assertEqual(total, 313)

    def test_lexical_collision_abstains_in_all_slices(self):
        t = CompoundTokenizer({'fo':1000, 'obar':1000, 'foobar':1})
        snapshot = prepare_compound(t, 'foobar')
        self.assertTrue(snapshot.decision.abstained)
        self.assertFalse(snapshot.decision.safe.is_compound)
        self.assertIsNotNone(snapshot.decision.competing_compound)
        for k in (1, 3, 16):
            d = snapshot.decision_top_k(k)
            self.assertTrue(d.abstained)
            self.assertEqual(d.reason, 'whole_word_vs_compound')
            self.assertTrue(d.safe.verify_round_trip())

    def test_tied_ambiguous_routes_get_one_fixed_ranking(self):
        t = CountingTokenizer({'aaaaa':15,'aaaaaa':16}, max_parts=8)
        word = 'a' * 44
        snapshot = prepare_compound(t, word)
        self.assertEqual(t.analyze_calls, 1)
        self.assertEqual(snapshot.analysis_top_k(2), snapshot.analysis_top_k(16)[:2])
        self.assertEqual(snapshot.decision_top_k(1).suggested,
                         snapshot.decision_top_k(16).suggested)
        self.assertEqual(t.analyze_calls, 1)
        # Do not silently substitute independent, narrower historical DP runs:
        # their tied lexical hypotheses can differ due per-state beam retention.
        narrower = t.analyze(word, top_k=2)
        self.assertEqual(len(narrower), 2)
        self.assertEqual(snapshot.analyses[0].word, word)

    def test_unicode_unknown_empty_nul(self):
        t = CompoundTokenizer({})
        for word in ('', '🐎', 'å\x00🐎', 'नमस्ते', 'snö väG'):
            prepared = prepare_compound(t, word)
            self.assertEqual(prepared.word, word)
            self.assertEqual(prepared.word_sha256, hashlib.sha256(word.encode()).hexdigest())
            self.assertTrue(prepared.decision.safe.verify_round_trip())
            self.assertEqual(prepared.analysis_top_k(1)[0].word, word)

    def test_types_and_invalid_unicode_rejected(self):
        t = CompoundTokenizer({})
        for bad in (None, b'bytes', 7, True):
            with self.assertRaises(TypeError):
                prepare_compound(t, bad)
        with self.assertRaises(TypeError):
            prepare_compound({}, 'word')
        with self.assertRaises(ValueError):
            prepare_compound(t, '\ud800')
        snapshot = prepare_compound(t, 'ok')
        for bad in (True, 0, -1, 17, 1.0, None):
            with self.assertRaises(ValueError):
                snapshot.analysis_top_k(bad)
            with self.assertRaises(ValueError):
                snapshot.decision_top_k(bad)
        with self.assertRaises(FrozenInstanceError):
            snapshot.word = 'changed'

    def test_fail_closed_for_corrupt_external_analyzer(self):
        class ForgedAnalyzer(CompoundTokenizer):
            def decide(self, word, *, top_k=3):
                from dataclasses import replace
                original = super().decide(word, top_k=top_k)
                return replace(original, word=word+'x')
        with self.assertRaisesRegex(ValueError, 'mismatched'):
            prepare_compound(ForgedAnalyzer({'ab':20}), 'ab')


if __name__ == '__main__':
    unittest.main()
