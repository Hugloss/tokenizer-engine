"""Prepared EXP028 decisions and source evidence: exact one-scan integration."""

from dataclasses import FrozenInstanceError, replace
import pickle
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.adaptive_compounds import AdaptiveCompoundTokenizer
from tokenizer_engine.adaptive_prepared import (
    PreparedAdaptiveCompound, prepare_adaptive_compound,
)
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_word
from tokenizer_engine.compiled_route_depths import compile_route_depths


class OneScanNoLegacyAPI(AdaptiveCompoundTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.scans = []

    def _edges(self, word, offset):
        self.scans.append((word, offset))
        return super()._edges(word, offset)

    def analyze(self, *args, **kwargs):
        raise AssertionError("prepare_adaptive_compound re-read through analyze")

    def decide(self, *args, **kwargs):
        raise AssertionError("prepare_adaptive_compound re-read through decide")


class PreparedAdaptiveTests(unittest.TestCase):
    def test_exact_parity_with_original_snapshot_and_all_slices(self):
        lexicon = {
            "skog": 20, "skogs": 4, "väg": 15,
            "snö": 16, "arbete": 40, "plats": 20,
            "foo": 500, "bar": 500, "foobar": 1,
        }
        original = CompoundTokenizer(lexicon)
        adaptive = AdaptiveCompoundTokenizer(lexicon)
        for word in ("skogsväg", "snöväg", "arbetsplats",
                     "foobar", "nonsens", "", "🐎", "å\x00🐎"):
            expected = prepare_compound(original, word)
            result = prepare_adaptive_compound(adaptive, word)
            self.assertIsInstance(result, PreparedAdaptiveCompound)
            self.assertEqual(result.snapshot, expected)
            self.assertEqual(result.word, word)
            self.assertEqual(result.evidence.top_k, 16)
            for k in (1, 3, 8, 16):
                self.assertEqual(result.analysis_top_k(k), expected.analysis_top_k(k))
                self.assertEqual(result.decision_top_k(k), expected.decision_top_k(k))

    def test_no_second_source_scan_or_hidden_legacy_helper(self):
        vocab = {"a" * i: i+1 for i in range(2, 11)}
        adapter = OneScanNoLegacyAPI(vocab, max_parts=6)
        for word in ("a"*12, "xyz", ""):
            adapter.scans.clear()
            result = prepare_adaptive_compound(adapter, word)
            self.assertEqual(adapter.scans, [(word, i) for i in range(len(word))])
            self.assertEqual(result.evidence.scanned_positions, len(word))
            self.assertEqual(result.snapshot.word, word)
            adapter.scans.clear()
            for k in (1, 3, 8, 16):
                _ = result.analysis_top_k(k)
                _ = result.decision_top_k(k)
            self.assertEqual(adapter.scans, [])

    def test_dense_and_known_word_abstention_are_preserved(self):
        vocab = {"fo": 500, "obar": 500, "foobar": 1,
                 "foo": 700, "bar": 600}
        original = CompoundTokenizer(vocab)
        prepared = prepare_adaptive_compound(AdaptiveCompoundTokenizer(vocab), "foobar")
        self.assertEqual(prepared.snapshot, prepare_compound(original, "foobar"))
        self.assertTrue(prepared.decision_top_k(1).abstained)
        self.assertFalse(prepared.decision_top_k(16).safe.is_compound)
        self.assertEqual(prepared.decision_top_k(16).reason, "whole_word_vs_compound")

    def test_existing_compiled_router_accepts_nested_original_snapshot(self):
        vocab = {"skog": 20, "skogs": 4, "väg": 15}
        word = "skogsväg"
        adapter = AdaptiveCompoundTokenizer(vocab)
        prepared = prepare_adaptive_compound(adapter, word)
        encode = lambda surface: list(surface.encode("utf-8"))
        decode = lambda ids: bytes(ids).decode("utf-8")
        plan = compile_route_depths(
            prepared.snapshot, encode, decode, depths=(1,3,8,16)
        )
        for k in (1, 3, 8, 16):
            direct = route_word(word, adapter, encode, decode, top_k=k)
            self.assertEqual(plan.route(k), direct)
            self.assertEqual(bytes(plan.route(k).ids), word.encode())

    def test_pickle_and_frozen_object(self):
        a = AdaptiveCompoundTokenizer({"snö": 20, "väg": 15})
        prepared = prepare_adaptive_compound(a, "snöväg")
        restored = pickle.loads(pickle.dumps(prepared))
        self.assertEqual(prepared, restored)
        with self.assertRaises(FrozenInstanceError):
            prepared.evidence = None

    def test_reject_unsafe_input_types_and_invalid_unicode(self):
        with self.assertRaises(TypeError):
            prepare_adaptive_compound(CompoundTokenizer({"ab": 10}), "abcd")
        with self.assertRaises(TypeError):
            prepare_adaptive_compound(AdaptiveCompoundTokenizer({"ab": 10}), 1)
        with self.assertRaises(ValueError):
            prepare_adaptive_compound(AdaptiveCompoundTokenizer({"ab": 10}), "\ud800")
        adapter = AdaptiveCompoundTokenizer({"ab": 10})
        prepared = prepare_adaptive_compound(adapter, "abcd")
        with self.assertRaises(ValueError):
            prepared.analysis_top_k(0)
        with self.assertRaises(ValueError):
            prepared.decision_top_k(17)
        with self.assertRaises(ValueError):
            replace(prepared, snapshot=prepare_compound(CompoundTokenizer({}), "other"))


if __name__ == "__main__":
    unittest.main()
