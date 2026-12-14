"""EXP030: source-once, path-local promotion, exact routing and negative controls."""

from dataclasses import FrozenInstanceError, asdict
import pickle
import random
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.streaming_compounds import (
    StreamingAnalysisEvidence, StreamingCompoundTokenizer,
)
from tokenizer_engine.compound_routing import route_word
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compiled_route_depths import compile_route_depths


class Counted(StreamingCompoundTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.scanned = []

    def _edges(self, word, offset):
        self.scanned.append((word, offset))
        return super()._edges(word, offset)


class StreamingBucketTests(unittest.TestCase):
    def test_dense_has_real_state_promotions_with_exact_rank(self):
        lexicon = {"a"*i: i+1 for i in range(2, 11)}
        normal = CompoundTokenizer(
            lexicon, max_parts=6, split_penalty=0.0, whole_bonus=0.0
        )
        bounded = BoundedCompoundTokenizer(
            lexicon, max_parts=6, split_penalty=0.0, whole_bonus=0.0
        )
        streaming = StreamingCompoundTokenizer(
            lexicon, max_parts=6, split_penalty=0.0, whole_bonus=0.0
        )
        for word in ("a"*12, "a"*16):
            evidence = streaming.analyze_with_evidence(word, top_k=16)
            self.assertIsInstance(evidence, StreamingAnalysisEvidence)
            self.assertGreater(evidence.promoted_state_count, 0)
            self.assertGreater(evidence.source_edge_count, 0)
            self.assertEqual(evidence.scanned_positions, len(word))
            self.assertEqual(evidence.analyses, normal.analyze(word, top_k=16))
            self.assertEqual(evidence.analyses, bounded.analyze(word, top_k=16))
            for k in (1, 3, 8, 16):
                self.assertEqual(streaming.analyze(word, top_k=k),
                                 normal.analyze(word, top_k=k))
                self.assertEqual(streaming.decide(word, top_k=k),
                                 normal.decide(word, top_k=k))

    def test_low_depth_never_promotes_but_preserves_original(self):
        lexicon = {"a"*i: i+1 for i in range(2, 11)}
        streaming = StreamingCompoundTokenizer(lexicon, max_parts=6)
        original = CompoundTokenizer(lexicon, max_parts=6)
        for k in (1, 2, 3):
            evidence = streaming.analyze_with_evidence("a"*14, top_k=k)
            self.assertEqual(evidence.promoted_state_count, 0)
            self.assertEqual(evidence.analyses, original.analyze("a"*14, top_k=k))

    def test_early_promotion_at_four_competitors(self):
        lexicon = {"a"*i: i+1 for i in range(2, 11)}
        streaming = StreamingCompoundTokenizer(lexicon, max_parts=6)
        evidence = streaming.analyze_with_evidence("a"*16, top_k=4)
        self.assertGreater(evidence.promoted_state_count, 0)
        self.assertEqual(evidence.analyses,
                         CompoundTokenizer(lexicon, max_parts=6).analyze("a"*16,top_k=4))

    def test_source_scan_exactly_once_per_input_codepoint(self):
        streaming = Counted({"skog": 20, "väg": 15, "snö": 18})
        for word in ("skogsväg", "snöväg", "nonexistent", "", "🐎"):
            streaming.scanned.clear()
            evidence = streaming.analyze_with_evidence(word, top_k=16)
            self.assertEqual(streaming.scanned, [(word,i) for i in range(len(word))])
            self.assertEqual(evidence.scanned_positions, len(word))
            streaming.scanned.clear()
            result = streaming.analyze(word, top_k=16)
            self.assertEqual(streaming.scanned, [(word,i) for i in range(len(word))])
            self.assertEqual(result, evidence.analyses)

    def test_empty_graph_and_nondefault_unknown_score_exact(self):
        streaming = StreamingCompoundTokenizer(
            {"skog": 10}, unknown_score=-3.0
        )
        original = CompoundTokenizer({"skog": 10}, unknown_score=-3.0)
        for word in ("unknown", "🐎🐎", "", "snö väG"):
            for k in (1, 3, 8, 16):
                evidence = streaming.analyze_with_evidence(word, top_k=k)
                self.assertEqual(evidence.analyses,
                                 original.analyze(word, top_k=k))
                self.assertEqual(streaming.decide(word, top_k=k),
                                 original.decide(word, top_k=k))
                if word:
                    self.assertEqual(evidence.source_edge_count, 0)
                    self.assertEqual(evidence.promoted_state_count, 0)

    def test_unicode_and_known_whole_collision_retained(self):
        vocabulary = {
            "skog": 20, "skogs": 4, "väg": 15, "snö": 18,
            "arbete": 50, "plats": 20, "tele": 500,
            "fon": 500, "telefon": 1,
        }
        original = CompoundTokenizer(vocabulary)
        streaming = StreamingCompoundTokenizer(vocabulary)
        for word in ("skogsväg", "snöväg", "arbetsplats", "telefon", "ཨོཾ"):
            for k in (1, 3, 8, 16):
                self.assertEqual(streaming.analyze(word, top_k=k),
                                 original.analyze(word, top_k=k))
                self.assertEqual(streaming.decide(word, top_k=k),
                                 original.decide(word, top_k=k))
            self.assertTrue(all(x.verify_round_trip()
                                for x in streaming.analyze(word, top_k=16)))
        self.assertTrue(streaming.decide("telefon").abstained)
        self.assertEqual(streaming.analyze("snöväg")[0].byte_boundaries,(4,))

    def test_complete_codec_routing_and_multi_depth_compiler(self):
        vocabulary = {"skogs": 5, "skog": 20, "väg": 15}
        streaming = StreamingCompoundTokenizer(vocabulary)
        original = CompoundTokenizer(vocabulary)
        encode = lambda surface: list(surface.encode("utf-8"))
        decode = lambda ids: bytes(ids).decode("utf-8")
        word = "skogsväg"
        snapshot = prepare_compound(streaming, word)
        compiled = compile_route_depths(snapshot, encode, decode,
                                        depths=(1,3,8,16))
        for k in (1,3,8,16):
            planned = compiled.route(k)
            expected = route_word(word, original, encode, decode, top_k=k)
            self.assertEqual(planned, expected)
            self.assertEqual(bytes(planned.ids), word.encode())

    def test_bounded_evidence_is_frozen_and_picklable(self):
        streaming = StreamingCompoundTokenizer({"snö": 20, "väg": 15})
        evidence = streaming.analyze_with_evidence("snöväg", top_k=16)
        with self.assertRaises(FrozenInstanceError):
            evidence.promoted_state_count = 900
        self.assertEqual(pickle.loads(pickle.dumps(evidence)), evidence)
        restored = pickle.loads(pickle.dumps(streaming))
        self.assertEqual(restored.analyze_with_evidence("snöväg"), 
                         streaming.analyze_with_evidence("snöväg"))

    def test_random_overlap_and_ties_reproduce_both_references(self):
        rng = random.Random(30030)
        alphabet = "abåç"
        for _ in range(10):
            vocabulary = {}
            for _ in range(15):
                word = "".join(rng.choices(alphabet, k=rng.randrange(2,6)))
                vocabulary[word] = rng.randrange(1,30)
            original = CompoundTokenizer(vocabulary, max_parts=5)
            bounded = BoundedCompoundTokenizer(vocabulary, max_parts=5)
            streaming = StreamingCompoundTokenizer(vocabulary, max_parts=5)
            for _ in range(10):
                word = "".join(rng.choices(alphabet, k=rng.randrange(2,15)))
                for k in (1,3,8,16):
                    got = streaming.analyze(word, top_k=k)
                    self.assertEqual(got, original.analyze(word, top_k=k))
                    self.assertEqual(got, bounded.analyze(word, top_k=k))
                    self.assertEqual(streaming.decide(word, top_k=k),
                                     original.decide(word, top_k=k))

    def test_bad_inputs_and_original_size_budget(self):
        streaming = StreamingCompoundTokenizer(
            {"snö": 30, "väg": 15}, max_word_length=24
        )
        for k in (0,-1,17,True):
            with self.assertRaises(ValueError):
                streaming.analyze_with_evidence("snöväg", top_k=k)
        with self.assertRaises(TypeError):
            streaming.analyze_with_evidence(123)
        with self.assertRaises(ValueError):
            streaming.analyze_with_evidence("x"*25)
        with self.assertRaises(ValueError):
            streaming.analyze_with_evidence("\ud800")


if __name__ == "__main__":
    unittest.main()
