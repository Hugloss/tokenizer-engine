"""EXP028: evidence, exact ranking, collision and single-scan regression checks."""

from dataclasses import FrozenInstanceError, asdict
import pickle
import random
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.adaptive_compounds import (
    AdaptiveAnalysisEvidence, AdaptiveCompoundTokenizer,
)
from tokenizer_engine.compound_routing import route_word
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compiled_route_depths import compile_route_depths


class OneScan(AdaptiveCompoundTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.scans = []

    def _edges(self, word, offset):
        self.scans.append((word, offset))
        return super()._edges(word, offset)


class AdaptiveCompoundTests(unittest.TestCase):
    def assert_full_reference_parity(self, tokenizer, word):
        kwargs = dict(
            allow_s=tokenizer.allow_s if hasattr(tokenizer, "allow_s") else True
        )
        # Build comparators with tokenizer's authored source dictionary.
        vocab = tokenizer._whole_weights
        for top_k in (1, 3, 8, 16):
            expected = CompoundTokenizer(
                vocab, max_parts=tokenizer.max_parts
            ).analyze(word, top_k=top_k)
            bounded = BoundedCompoundTokenizer(
                vocab, max_parts=tokenizer.max_parts
            ).analyze(word, top_k=top_k)
            observed = tokenizer.analyze(word, top_k=top_k)
            self.assertEqual(observed, expected)
            self.assertEqual(observed, bounded)

    def test_dense_admission_preserves_reproducibility_and_exact_route(self):
        lexicon = {"a" * i: i + 1 for i in range(2, 11)}
        adaptive = AdaptiveCompoundTokenizer(
            lexicon, max_parts=6, split_penalty=0.0, whole_bonus=0.0
        )
        default = CompoundTokenizer(
            lexicon, max_parts=6, split_penalty=0.0, whole_bonus=0.0
        )
        bounded = BoundedCompoundTokenizer(
            lexicon, max_parts=6, split_penalty=0.0, whole_bonus=0.0
        )
        for word in ("a" * 12, "a" * 16):
            evidence = adaptive.analyze_with_evidence(word, top_k=16)
            self.assertEqual(evidence.strategy, "bounded")
            self.assertGreaterEqual(
                evidence.source_edge_count, evidence.threshold
            )
            self.assertEqual(evidence.scanned_positions, len(word))
            self.assertEqual(evidence.analyses, default.analyze(word, top_k=16))
            self.assertEqual(evidence.analyses, bounded.analyze(word, top_k=16))
            for top_k in (1, 3, 8, 16):
                result = adaptive.analyze(word, top_k=top_k)
                self.assertEqual(
                    asdict(result[0]), asdict(default.analyze(word, top_k=top_k)[0])
                )
                self.assertEqual(result, bounded.analyze(word, top_k=top_k))
                self.assertEqual(
                    adaptive.decide(word, top_k=top_k),
                    default.decide(word, top_k=top_k)
                )

    def test_predeclared_sparse_and_unicode_choose_original(self):
        lexicon = {
            "skog": 20, "skogs": 4, "väg": 12,
            "snö": 23, "arbete": 30, "plats": 20,
            "telefon": 3, "tele": 80, "fon": 100,
        }
        adapter = AdaptiveCompoundTokenizer(lexicon)
        default = CompoundTokenizer(lexicon)
        for word in ("skogsväg", "snöväg", "arbetsplats",
                     "telefon", "nonsens", "", "🐎", "å\x00🐎"):
            evidence = adapter.analyze_with_evidence(word, top_k=16)
            self.assertEqual(evidence.strategy, "original")
            self.assertEqual(evidence.analyses, default.analyze(word, top_k=16))
            self.assertEqual(adapter.decide(word),
                             default.decide(word))
            self.assertEqual(evidence.scanned_positions, len(word))
            self.assertTrue(all(x.verify_round_trip() for x in evidence.analyses))
            self.assertIsInstance(evidence, AdaptiveAnalysisEvidence)

    def test_no_second_lexical_pass_and_no_counter_leakage(self):
        lexicon = {"a" * i: i+1 for i in range(2, 11)}
        adapter = OneScan(lexicon, max_parts=6)
        for word in ("a" * 12, "nonexistent", "", "a" * 16):
            adapter.scans.clear()
            evidence = adapter.analyze_with_evidence(word, top_k=16)
            self.assertEqual(adapter.scans, [(word, i) for i in range(len(word))])
            self.assertEqual(evidence.scanned_positions, len(word))
            adapter.scans.clear()
            analyses = adapter.analyze(word, top_k=16)
            self.assertEqual(adapter.scans, [(word, i) for i in range(len(word))])
            self.assertEqual(evidence.analyses, analyses)
        self.assertFalse(hasattr(adapter, "_word_cache"))

    def test_public_evidence_is_frozen_and_picklable(self):
        adapter = AdaptiveCompoundTokenizer(
            {"skog": 20, "väg": 12, "tele": 80, "fon": 90},
        )
        evidence = adapter.analyze_with_evidence("skogsväg", top_k=16)
        with self.assertRaises(FrozenInstanceError):
            evidence.source_edge_count = 0
        self.assertEqual(pickle.loads(pickle.dumps(evidence)), evidence)
        restored = pickle.loads(pickle.dumps(adapter))
        self.assertEqual(restored.analyze_with_evidence("skogsväg"),
                         adapter.analyze_with_evidence("skogsväg"))

    def test_dense_with_k_below_four_does_not_activate_bounded(self):
        adapter = AdaptiveCompoundTokenizer(
            {"a" * i: i+1 for i in range(2, 11)}, max_parts=6,
        )
        for k in (1, 2, 3):
            evidence = adapter.analyze_with_evidence("a"*12, top_k=k)
            self.assertEqual(evidence.strategy, "original")
        for k in (4, 8, 16):
            self.assertEqual(adapter.analyze_with_evidence("a"*12, top_k=k).strategy,
                             "bounded")

    def test_max_parts_two_forces_original(self):
        adapter = AdaptiveCompoundTokenizer(
            {"a" * i: i+1 for i in range(2, 11)}, max_parts=2,
        )
        self.assertEqual(
            adapter.analyze_with_evidence("a" * 16, top_k=16).strategy,
            "original"
        )

    def test_known_word_abstention_and_codec_routing_equal(self):
        vocab = {"fo": 100, "obar": 100, "foobar": 1,
                 "foo": 120, "bar": 90}
        adapter, original = AdaptiveCompoundTokenizer(vocab), CompoundTokenizer(vocab)
        for top_k in (1, 3, 8, 16):
            self.assertEqual(adapter.decide("foobar", top_k=top_k),
                             original.decide("foobar", top_k=top_k))
            encode = lambda surface: list(surface.encode("utf-8"))
            decode = lambda ids: bytes(ids).decode("utf-8")
            adapted = route_word("foobar", adapter, encode, decode, top_k=top_k)
            baseline = route_word("foobar", original, encode, decode, top_k=top_k)
            self.assertEqual(adapted, baseline)
            self.assertTrue(adapted.protected_known_word)
        snapshot = prepare_compound(adapter, "foobar")
        planned = compile_route_depths(
            snapshot,
            lambda s: list(s.encode("utf-8")),
            lambda ids: bytes(ids).decode("utf-8"),
            depths=(1,3,8,16),
        )
        for k in (1,3,8,16):
            self.assertEqual(planned.route(k).ids,
                             route_word("foobar", adapter,
                                        lambda s: list(s.encode("utf-8")),
                                        lambda ids: bytes(ids).decode("utf-8"),
                                        top_k=k).ids)

    def test_random_small_lexicons_exactly_replay_original(self):
        rng = random.Random(28028)
        alphabet = "abåç"
        for i in range(10):
            vocabulary = {}
            for _ in range(12):
                w = "".join(rng.choices(alphabet, k=rng.randrange(2,6)))
                vocabulary[w] = rng.randrange(1,30)
            original = CompoundTokenizer(vocabulary, max_parts=5)
            bounded = BoundedCompoundTokenizer(vocabulary, max_parts=5)
            adaptive = AdaptiveCompoundTokenizer(vocabulary, max_parts=5)
            for _ in range(10):
                word = "".join(rng.choices(alphabet, k=rng.randrange(2,13)))
                for k in (1,3,8,16):
                    self.assertEqual(adaptive.analyze(word, top_k=k),
                                     original.analyze(word, top_k=k))
                    self.assertEqual(adaptive.analyze(word, top_k=k),
                                     bounded.analyze(word, top_k=k))
                    self.assertEqual(adaptive.decide(word, top_k=k),
                                     original.decide(word, top_k=k))

    def test_invalid_unicode_and_limits_fail_closed(self):
        adapter = AdaptiveCompoundTokenizer({"snö": 20, "väg": 20}, max_word_length=24)
        for k in (0,-1,17,True):
            with self.assertRaises(ValueError):
                adapter.analyze_with_evidence("snöväg", top_k=k)
        with self.assertRaises(TypeError):
            adapter.analyze_with_evidence(123)
        with self.assertRaises(ValueError):
            adapter.analyze_with_evidence("x"*25)
        with self.assertRaises(ValueError):
            adapter.analyze_with_evidence("\ud800")


if __name__ == "__main__":
    unittest.main()
