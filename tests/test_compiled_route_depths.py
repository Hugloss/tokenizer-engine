"""EXP023 public API controls: exact route parity and no repeated callbacks."""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.compiled_route_depths import compile_route_depths


class Codec:
    def __init__(self, pieces=()):
        self.tokens = {text: 2001 + i for i, text in enumerate(pieces)}
        self.inverse = {code: text.encode("utf-8") for text, code in self.tokens.items()}
        self.encoding = 0
        self.decoding = 0

    def encode(self, text):
        self.encoding += 1
        if text in self.tokens:
            return [self.tokens[text]]
        return [1000 + byte for byte in text.encode("utf-8")]

    def decode(self, ids):
        self.decoding += 1
        return b"".join(self.inverse[token] if token in self.inverse
                        else bytes((token - 1000,)) for token in ids).decode("utf-8")


class CompiledRouteControls(unittest.TestCase):
    def assert_parity(self, splitter, word, pieces=(), protected=True,
                      depths=(1, 3, 8, 16)):
        snapshot = prepare_compound(splitter, word)
        direct_codec = Codec(pieces)
        compiled_codec = Codec(pieces)
        direct = tuple(route_decision(snapshot.decision_top_k(k),
                                      direct_codec.encode, direct_codec.decode,
                                      protect_known_words=protected)
                       for k in depths)
        plan = compile_route_depths(
            snapshot, compiled_codec.encode, compiled_codec.decode,
            depths=depths, protect_known_words=protected,
        )
        self.assertEqual(direct, tuple(plan.route(k) for k in depths))
        self.assertEqual(plan.routes, tuple(zip(depths, direct)))
        self.assertEqual(plan.full_route, direct[-1])
        self.assertEqual(plan.word, word)
        self.assertEqual(plan.physical_encoder_calls, compiled_codec.encoding)
        self.assertEqual(plan.physical_decoder_calls, compiled_codec.decoding)
        self.assertEqual(plan.physical_encoder_calls, direct[-1].encoder_calls)
        self.assertEqual(plan.physical_decoder_calls, direct[-1].decoder_calls)
        for route in direct:
            self.assertEqual(compiled_codec.decode(list(route.ids)), word)
        return plan, direct, direct_codec

    def test_selected_compound_accepted_with_s_linker(self):
        plan, direct, source = self.assert_parity(
            CompoundTokenizer({"skog": 30, "väg": 40}),
            "skogsväg", ("skogs", "väg"))
        self.assertEqual(direct[-1].source, "compound")
        self.assertGreater(direct[-1].saved_tokens, 0)
        self.assertTrue(any(c.outcome == "accepted" for c in direct[-1].candidates))
        self.assertLess(plan.physical_encoder_calls, source.encoding)
        self.assertLess(plan.physical_decoder_calls, source.decoding)

    def test_protected_known_complete_word_and_opt_out(self):
        tokenizer = CompoundTokenizer({"skogsväg": 80, "skog": 80, "väg": 80})
        safe, _, _ = self.assert_parity(tokenizer, "skogsväg", ("skogs", "väg"))
        self.assertTrue(safe.full_route.protected_known_word)
        self.assertEqual(safe.full_route.source, "whole")
        forced, direct, _ = self.assert_parity(
            tokenizer, "skogsväg", ("skogs", "väg"), protected=False)
        self.assertFalse(forced.full_route.protected_known_word)
        self.assertEqual(direct[-1].source, "compound")

    def test_unicode_nul_emoji_and_empty_unknown(self):
        splitter = CompoundTokenizer({"räka": 30, "smör": 30, "väg": 40})
        for word in ("räksmör", "räksmörväg", "🐎", "a\x00b", "", "öä"):
            with self.subTest(word=word):
                self.assert_parity(splitter, word)

    def test_deduplicated_surface_candidates_and_multiple_depths(self):
        splitter = CompoundTokenizer({
            "aa": 9, "aaa": 10, "aaaa": 11,
            "aaaaa": 12, "aaaaaa": 13,
        }, min_lexeme_length=2, max_parts=6)
        self.assert_parity(splitter, "aaaaaaaaaa", ("aaaa", "aaaaaa"))
        self.assert_parity(splitter, "aaaaaaaaaa", ("aaaa", "aaaaaa"),
                           depths=(2, 4, 6, 16))

    def test_missing_depth_does_not_run_codec(self):
        splitter = CompoundTokenizer({"skog": 20, "väg": 20})
        snapshot = prepare_compound(splitter, "skogsväg")
        codec = Codec(("skogs", "väg"))
        plan = compile_route_depths(snapshot, codec.encode, codec.decode,
                                    depths=(1, 8, 16))
        original_calls = codec.encoding, codec.decoding
        for depth in (1, 8, 16):
            for _ in range(10):
                self.assertEqual(plan.route(depth).word, "skogsväg")
        self.assertEqual(original_calls, (codec.encoding, codec.decoding))
        with self.assertRaises(KeyError):
            plan.route(3)
        with self.assertRaises(TypeError):
            plan.route(True)

    def test_input_depths_rejected(self):
        snapshot = prepare_compound(CompoundTokenizer({"skog": 20}), "skog")
        codec = Codec()
        for bad in ((), [1, 3], (0,), (17,), (1, True), (2, 1),
                    (1, 1), ("1",), (1, 3.0)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compile_route_depths(snapshot, codec.encode, codec.decode, depths=bad)
        with self.assertRaises(TypeError):
            compile_route_depths(None, codec.encode, codec.decode)
        with self.assertRaises(TypeError):
            compile_route_depths(snapshot, codec.encode, codec.decode,
                                 protect_known_words=1)

    def test_original_budget_and_decoder_errors_propagate(self):
        snapshot = prepare_compound(
            CompoundTokenizer({"skog": 20, "väg": 20}), "skogsväg")
        codec = Codec()
        with self.assertRaisesRegex(ValueError, "exceeded token budget"):
            compile_route_depths(snapshot, codec.encode, codec.decode,
                                 max_token_ids=1)
        with self.assertRaisesRegex(ValueError, "cannot reconstruct"):
            compile_route_depths(snapshot, codec.encode,
                                 lambda ids: "wrong")
        with self.assertRaisesRegex(ValueError, "non-integer/negative"):
            compile_route_depths(snapshot, lambda text: [True], codec.decode)
        with self.assertRaisesRegex(ValueError, "non-integer/negative"):
            compile_route_depths(snapshot, lambda text: [1.5], codec.decode)

    def test_small_requested_rank_does_not_materialize_unused_depth(self):
        splitter = CompoundTokenizer({"skog": 20, "väg": 20})
        snapshot = prepare_compound(splitter, "skogsväg")
        codec = Codec(("skogs", "väg"))
        plan = compile_route_depths(snapshot, codec.encode, codec.decode,
                                    depths=(1,))
        self.assertEqual(plan.depths, (1,))
        self.assertEqual(plan.routes[0][1].source, "compound")

    def test_immutable_results_and_no_mutable_global_cache(self):
        from dataclasses import FrozenInstanceError
        splitter = CompoundTokenizer({"skog": 20, "väg": 20})
        snapshot = prepare_compound(splitter, "skogsväg")
        one = Codec(("skogs", "väg"))
        two = Codec(("skogs", "väg"))
        plan = compile_route_depths(snapshot, one.encode, one.decode)
        second = compile_route_depths(snapshot, two.encode, two.decode)
        self.assertEqual(plan.routes, second.routes)
        self.assertGreater(two.encoding, 0)
        with self.assertRaises(FrozenInstanceError):
            plan.word = "other"
        with self.assertRaises(TypeError):
            plan.routes[0] = (1, None)


if __name__ == "__main__":
    unittest.main()
