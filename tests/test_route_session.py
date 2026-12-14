"""EXP019 authored controls: explicit word/codec cache scope and byte-safe parity.

No Swedish lexical gold, licensed corpus, generative tokenizer quality, or
trained model is tested. The existing router remains the reference algorithm.
"""

import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.route_session import RouteReuseSession


class Codec:
    """Deterministic reversible toy ID map; not a trained tokenizer."""

    def __init__(self, pieces=()):
        self.pieces = {word: 2001 + i for i, word in enumerate(pieces)}
        self.reverse = {value: word.encode("utf-8") for word, value in self.pieces.items()}
        self.encode_calls = 0
        self.decode_calls = 0

    def encode(self, text):
        self.encode_calls += 1
        if text in self.pieces:
            return [self.pieces[text]]
        return [1000 + b for b in text.encode("utf-8")]

    def decode(self, ids):
        self.decode_calls += 1
        parts = []
        for token in ids:
            parts.append(self.reverse[token] if token in self.reverse
                         else bytes((token - 1000,)))
        return b"".join(parts).decode("utf-8")


class SessionControls(unittest.TestCase):
    def test_exact_route_evidence_across_four_consumer_depths(self):
        splitter = CompoundTokenizer({"skog": 100, "skogs": 20, "väg": 100})
        snapshot = prepare_compound(splitter, "skogsväg")
        base = Codec(("skogs", "väg"))
        shared = Codec(("skogs", "väg"))
        session = RouteReuseSession(snapshot.word, shared.encode, shared.decode)
        depths = (1, 3, 8, 16)
        direct = tuple(route_decision(snapshot.decision_top_k(k), base.encode, base.decode)
                       for k in depths)
        cached = tuple(session.route(snapshot.decision_top_k(k)) for k in depths)
        self.assertEqual(direct, cached)  # includes per-call counters, candidates and decisions
        for route in cached:
            self.assertEqual(shared.decode(list(route.ids)), snapshot.word)
            self.assertEqual(route.decision.word, snapshot.word)
        self.assertTrue(any(r.source == "compound" for r in cached))
        self.assertLess(session.stats.encoder_calls, base.encode_calls)
        self.assertLess(session.stats.decoder_calls, base.decode_calls)
        self.assertGreater(session.stats.encoder_cache_hits, 0)
        self.assertGreater(session.stats.decoder_cache_hits, 0)
        self.assertEqual(session.stats.encoder_calls, shared.encode_calls)
        # One explicit decoded verification is performed above for each k.
        self.assertEqual(session.stats.decoder_calls + len(depths), shared.decode_calls)
        with self.assertRaises(TypeError):
            session.encoded_surfaces["skogsväg"] = ()
        with self.assertRaises(TypeError):
            session.decoded_ids[()] = ""

    def test_known_word_protected_at_all_depths_and_explicit_opt_out(self):
        snapshot = prepare_compound(
            CompoundTokenizer({"fo": 500, "obar": 500, "foobar": 1}),
            "foobar")
        direct = Codec(("fo", "obar"))
        reused = Codec(("fo", "obar"))
        session = RouteReuseSession(snapshot.word, reused.encode, reused.decode)
        for k in (1, 3, 8, 16):
            decision = snapshot.decision_top_k(k)
            original = route_decision(decision, direct.encode, direct.decode)
            cached = session.route(decision)
            self.assertEqual(original, cached)
            self.assertTrue(cached.protected_known_word)
            self.assertEqual(cached.source, "whole")
        direct_out = route_decision(
            snapshot.decision_top_k(16), direct.encode, direct.decode,
            protect_known_words=False)
        shared_out = session.route(snapshot.decision_top_k(16),
                                   protect_known_words=False)
        self.assertEqual(direct_out, shared_out)
        self.assertEqual(shared_out.source, "compound")

    def test_unknown_unicode_nul_emoji_empty_byte_parity(self):
        splitter = CompoundTokenizer({})
        for word in ("", "🐎", "å" + chr(0) + "🐎", "नमस्ते", "snö väg"):
            with self.subTest(word=repr(word)):
                snap = prepare_compound(splitter, word)
                baseline = Codec()
                coded = Codec()
                session = RouteReuseSession(word, coded.encode, coded.decode)
                for k in (1, 8, 16):
                    d = snap.decision_top_k(k)
                    self.assertEqual(route_decision(d, baseline.encode, baseline.decode),
                                     session.route(d))
                self.assertEqual(coded.decode(list(session.route(snap.decision_top_k(8)).ids)),
                                 word)

    def test_shorter_invalid_decoder_is_never_cached_as_success(self):
        splitter = CompoundTokenizer({"ab": 20, "cd": 20})
        snap = prepare_compound(splitter, "abcd")
        calls = {"encode": 0, "decode": 0}

        def encode(text):
            calls["encode"] += 1
            return {"abcd": [201, 202, 203, 204], "ab": [11], "cd": [12]}[text]

        def decode(ids):
            calls["decode"] += 1
            if ids == [11, 12]:
                return "wxyz"  # shorter, but wrong reconstruction
            return "".join({201: "a", 202: "b", 203: "c", 204: "d"}[i]
                           for i in ids)

        baseline = route_decision(snap.decision_top_k(8), encode, decode)
        session = RouteReuseSession("abcd", encode, decode)
        first = session.route(snap.decision_top_k(8))
        next_route = session.route(snap.decision_top_k(8))
        self.assertEqual(first, baseline)
        self.assertEqual(next_route, baseline)
        self.assertEqual(first.source, "whole")
        self.assertEqual(first.candidates[-1].outcome, "decode_mismatch")
        self.assertNotIn((11, 12), session.decoded_ids)
        self.assertIn((201, 202, 203, 204), session.decoded_ids)

    def test_explicit_scope_and_rebinding_guards(self):
        alpha = prepare_compound(CompoundTokenizer({}), "abc")
        beta = prepare_compound(CompoundTokenizer({}), "xyz")
        one = Codec()
        two = Codec(("abc",))
        a = RouteReuseSession("abc", one.encode, one.decode)
        b = RouteReuseSession("abc", two.encode, two.decode)
        self.assertEqual(a.stats.cached_entries, 0)
        self.assertEqual(b.stats.cached_entries, 0)
        self.assertEqual(a.route(alpha.decision).source, "whole")
        self.assertEqual(b.route(alpha.decision).source, "whole")
        self.assertNotEqual(a.route(alpha.decision).ids, b.route(alpha.decision).ids)
        self.assertEqual(a.stats.encoder_calls, 1)
        self.assertEqual(b.stats.encoder_calls, 1)
        with self.assertRaisesRegex(ValueError, "different source word"):
            a.route(beta.decision)
        with self.assertRaises(AttributeError):
            a._word = "xyz"
        with self.assertRaises(AttributeError):
            a._encode = two.encode
        with self.assertRaises(AttributeError):
            a._decoded = {}
        with self.assertRaises(AttributeError):
            a.word = "xyz"

    def test_memory_budgets_skip_cache_without_changing_routing(self):
        snap = prepare_compound(CompoundTokenizer({"skogs": 20, "väg": 20}), "skogsväg")
        base = Codec(("skogs", "väg"))
        low = Codec(("skogs", "väg"))
        session = RouteReuseSession("skogsväg", low.encode, low.decode,
                                    max_cache_entries=1, max_cached_ids=1,
                                    max_cached_text_bytes=1)
        for k in (1, 3, 8, 16):
            d = snap.decision_top_k(k)
            self.assertEqual(route_decision(d, base.encode, base.decode),
                             session.route(d))
        self.assertLessEqual(session.stats.cached_entries, 1)
        self.assertLessEqual(session.stats.cached_token_ids, 1)
        self.assertLessEqual(session.stats.cached_text_bytes, 1)
        self.assertGreater(session.stats.skipped_admissions, 0)

    def test_bad_encoder_types_and_budget_fail_same_as_original_router(self):
        snap = prepare_compound(CompoundTokenizer({}), "abc")
        valid_dec = lambda ids: "abc"
        encoders = (
            lambda _: "abc",
            lambda _: [True],
            lambda _: [-1],
            lambda _: [1, 2, 3, 4, 5],
            lambda _: [],
            lambda _: 123,
        )
        for enc in encoders:
            with self.subTest(encoder=repr(enc)):
                def run_original():
                    return route_decision(snap.decision, enc, valid_dec, max_token_ids=3)
                def run_cached():
                    return RouteReuseSession(
                        "abc", enc, valid_dec, max_token_ids=3).route(snap.decision)
                with self.assertRaises((ValueError, TypeError)) as left:
                    run_original()
                with self.assertRaises(type(left.exception)) as right:
                    run_cached()
                self.assertEqual(str(left.exception), str(right.exception))

    def test_bad_decoder_and_exceptions_do_not_enter_cache(self):
        snap = prepare_compound(CompoundTokenizer({}), "abc")
        enc = lambda text: list(text.encode("utf-8"))
        for dec in (lambda _: 123, lambda _: "\ud800", lambda _: "wrong"):
            with self.subTest(decoder=repr(dec)):
                session = RouteReuseSession("abc", enc, dec)
                with self.assertRaises((TypeError, ValueError)):
                    session.route(snap.decision)
                self.assertEqual(dict(session.decoded_ids), {})
        calls = {"n": 0}

        def broken(_):
            calls["n"] += 1
            raise ValueError("temporary codec failure")

        session = RouteReuseSession("abc", enc, broken)
        for _ in range(2):
            with self.assertRaisesRegex(ValueError, "temporary"):
                session.route(snap.decision)
        self.assertEqual(calls["n"], 2)
        self.assertEqual(session.stats.decoder_calls, 2)
        self.assertEqual(len(session.decoded_ids), 0)

    def test_invalid_args_and_utf8_word(self):
        basic = Codec()
        invalid = (
            {"word": "x", "max_token_ids": True},
            {"word": "x", "max_cache_entries": 0},
            {"word": "x", "max_cached_ids": -2},
            {"word": "x", "max_cached_text_bytes": 0},
            {"word": "x", "max_token_ids": 1_000_001},
        )
        for kw in invalid:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                RouteReuseSession(encode=basic.encode, decode=basic.decode, **kw)
        with self.assertRaises(ValueError):
            RouteReuseSession("\ud800", basic.encode, basic.decode)
        with self.assertRaises(TypeError):
            RouteReuseSession(123, basic.encode, basic.decode)
        with self.assertRaises(TypeError):
            RouteReuseSession("abc", None, basic.decode)


if __name__ == "__main__":
    unittest.main()
