"""EXP031: full conservative streaming evidence without a second source scan."""

from dataclasses import FrozenInstanceError, replace
import pickle
import unittest

from tokenizer_engine.compounds import (
    CompoundAnalysis, CompoundPiece, CompoundTokenizer,
)
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_prepared import (
    PreparedStreamingCompound, prepare_streaming_compound,
)
from tokenizer_engine.prepared_from_analyses import compile_compound_snapshot_from_analyses
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_word
from tokenizer_engine.compiled_route_depths import compile_route_depths
from tokenizer_engine.adaptive_compounds import AdaptiveCompoundTokenizer
from tokenizer_engine.adaptive_prepared import prepare_adaptive_compound


class CountedNoLegacy(StreamingCompoundTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.scans = []

    def _edges(self, word, offset):
        self.scans.append((word, offset))
        return super()._edges(word, offset)

    def analyze(self, *args, **kwargs):
        raise AssertionError("Prepared one-pass helper must not call analyze")

    def decide(self, *args, **kwargs):
        raise AssertionError("Prepared one-pass helper must not call decide")


class PreparedStreamingTests(unittest.TestCase):
    def test_exact_original_snapshot_all_depths_and_swedish_style_links(self):
        lexicon = {
            "skog": 20, "skogs": 4, "väg": 15, "snö": 18,
            "arbete": 40, "plats": 20, "tele": 500, "fon": 500,
            "telefon": 1, "foo": 500, "bar": 500, "foobar": 1,
        }
        original = CompoundTokenizer(lexicon)
        streaming = StreamingCompoundTokenizer(lexicon)
        adaptive = AdaptiveCompoundTokenizer(lexicon)
        for word in ("skogsväg", "snöväg", "arbetsplats", "telefon",
                     "foobar", "nonsens", "", "🐎", "å\x00🐎"):
            expected = prepare_compound(original, word)
            result = prepare_streaming_compound(streaming, word)
            self.assertIsInstance(result, PreparedStreamingCompound)
            self.assertEqual(result.snapshot, expected)
            self.assertEqual(result.evidence.top_k, 16)
            self.assertEqual(result.evidence.scanned_positions, len(word))
            self.assertEqual(result.word, word)
            self.assertEqual(
                prepare_adaptive_compound(adaptive, word).snapshot, expected
            )
            for k in (1, 3, 8, 16):
                self.assertEqual(result.analysis_top_k(k),
                                 expected.analysis_top_k(k))
                self.assertEqual(result.decision_top_k(k),
                                 expected.decision_top_k(k))

    def test_one_scan_and_no_second_legacy_analyzer(self):
        lexicon = {"a"*i:i+1 for i in range(2, 11)}
        streaming = CountedNoLegacy(lexicon, max_parts=6)
        for word in ("a"*12, "a"*16, "nonexistent", "", "🐎"):
            streaming.scans.clear()
            result = prepare_streaming_compound(streaming, word)
            self.assertEqual(streaming.scans, [(word, i) for i in range(len(word))])
            self.assertEqual(result.scanned_positions, len(word))
            self.assertEqual(result.evidence.source_edge_count,
                             result.source_edge_count)
            streaming.scans.clear()
            for k in (1, 3, 8, 16):
                _ = result.analysis_top_k(k)
                _ = result.decision_top_k(k)
            self.assertEqual(streaming.scans, [])

    def test_shared_factory_does_not_read_lexical_source(self):
        lexicon = {"skog": 20, "skogs": 4, "väg": 15}
        streaming = CountedNoLegacy(lexicon)
        word = "skogsväg"
        evidence = streaming.analyze_with_evidence(word, top_k=16)
        streaming.scans.clear()
        derived = compile_compound_snapshot_from_analyses(
            streaming, word, evidence.analyses
        )
        self.assertEqual(streaming.scans, [])
        self.assertEqual(
            derived, prepare_compound(CompoundTokenizer(lexicon), word)
        )

    def test_known_whole_collision_and_compiled_codec_route(self):
        lexicon = {"fo": 500, "obar": 500, "foobar": 1,
                   "foo": 500, "bar": 500}
        word = "foobar"
        streaming = StreamingCompoundTokenizer(lexicon)
        prepared = prepare_streaming_compound(streaming, word)
        expected = prepare_compound(CompoundTokenizer(lexicon), word)
        self.assertEqual(prepared.snapshot, expected)
        self.assertTrue(prepared.decision_top_k(1).abstained)
        self.assertFalse(prepared.decision_top_k(16).safe.is_compound)
        encode = lambda surface: list(surface.encode("utf-8"))
        decode = lambda ids: bytes(ids).decode("utf-8")
        plan = compile_route_depths(
            prepared.snapshot, encode, decode, depths=(1,3,8,16),
        )
        for k in (1, 3, 8, 16):
            direct = route_word(word, streaming, encode, decode, top_k=k)
            self.assertEqual(plan.route(k), direct)
            self.assertEqual(bytes(plan.route(k).ids), word.encode())

    def test_immutable_picklable_prepared_evidence_and_tokenizer(self):
        streaming = StreamingCompoundTokenizer({"snö": 20, "väg": 15})
        prepared = prepare_streaming_compound(streaming, "snöväg")
        self.assertEqual(pickle.loads(pickle.dumps(prepared)), prepared)
        self.assertEqual(
            prepare_streaming_compound(pickle.loads(pickle.dumps(streaming)), "snöväg"),
            prepared,
        )
        with self.assertRaises(FrozenInstanceError):
            prepared.source_edge_count = 0

    def test_bad_types_invalid_unicode_and_wrong_word_fail_closed(self):
        tokenizer = StreamingCompoundTokenizer({"snö": 20, "väg": 15})
        with self.assertRaises(TypeError):
            prepare_streaming_compound(CompoundTokenizer({"ab": 10}), "abcd")
        with self.assertRaises(TypeError):
            prepare_streaming_compound(tokenizer, 0)
        with self.assertRaises(ValueError):
            prepare_streaming_compound(tokenizer, "\ud800")
        with self.assertRaises(TypeError):
            compile_compound_snapshot_from_analyses(123, "word", ())
        with self.assertRaises(TypeError):
            compile_compound_snapshot_from_analyses(tokenizer, 123, ())
        with self.assertRaises(ValueError):
            compile_compound_snapshot_from_analyses(tokenizer, "word", [])
        with self.assertRaises(ValueError):
            compile_compound_snapshot_from_analyses(tokenizer, "word", ())
        correct = tokenizer.analyze("snöväg", top_k=16)
        with self.assertRaises(ValueError):
            compile_compound_snapshot_from_analyses(tokenizer, "other", correct)
        forged = CompoundAnalysis(
            "snöväg", (CompoundPiece("snö", "snö", 1, 4, 0, 4),),
            1.0, "recognized",
        )
        with self.assertRaises(ValueError):
            compile_compound_snapshot_from_analyses(tokenizer, "snöväg", (forged,))
        prepared = prepare_streaming_compound(tokenizer, "snöväg")
        with self.assertRaises(ValueError):
            prepared.analysis_top_k(0)
        with self.assertRaises(ValueError):
            prepared.decision_top_k(17)
        with self.assertRaises(ValueError):
            replace(prepared, snapshot=prepare_compound(CompoundTokenizer({}), "other"))

    def test_original_default_source_results_are_unchanged(self):
        lexicon = {"skog": 20, "skogs": 5, "väg": 15}
        original = CompoundTokenizer(lexicon)
        streaming = StreamingCompoundTokenizer(lexicon)
        for word in ("skogsväg", "nonsens", "skog"):
            for k in (1,3,8,16):
                self.assertEqual(original.analyze(word, top_k=k),
                                 streaming.analyze(word, top_k=k))
                self.assertEqual(original.decide(word, top_k=k),
                                 streaming.decide(word, top_k=k))


if __name__ == "__main__":
    unittest.main()
