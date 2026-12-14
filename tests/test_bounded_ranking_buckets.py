"""EXP027 bounded keyed insertion: public-behavior and dense-tie controls."""

from dataclasses import asdict
import math
import random
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.compound_routing import route_word
from tokenizer_engine.compound_snapshot import prepare_compound


class BoundedRankingBucketTests(unittest.TestCase):
    def test_explicit_opt_in_is_not_the_default(self):
        self.assertIsNot(BoundedCompoundTokenizer, CompoundTokenizer)
        self.assertTrue(issubclass(BoundedCompoundTokenizer, CompoundTokenizer))
        original = CompoundTokenizer({"skog": 20, "väg": 15})
        optimized = BoundedCompoundTokenizer({"skog": 20, "väg": 15})
        self.assertIsNot(type(original), type(optimized))
        self.assertEqual(original.analyze("skogsväg", top_k=16),
                         optimized.analyze("skogsväg", top_k=16))
        self.assertEqual(original.decide("skogsväg", top_k=16),
                         optimized.decide("skogsväg", top_k=16))

    def test_dense_repeated_character_rankings_are_stable_across_calls(self):
        tokenizer = BoundedCompoundTokenizer(
            {"a" * i: i + 1 for i in range(2, 11)},
            max_parts=6, split_penalty=0.0, whole_bonus=0.0, allow_s=False,
        )
        for length in (11, 12, 14, 16, 20, 25):
            word = "a" * length
            for top_k in (1, 2, 3, 8, 16):
                first = tokenizer.analyze(word, top_k=top_k)
                second = tokenizer.analyze(word, top_k=top_k)
                self.assertEqual(asdict_list(first), asdict_list(second))
                self.assertTrue(all(x.verify_round_trip() for x in first))
                self.assertEqual(len(first), top_k)
                self.assertTrue(all(
                    first[i].score >= first[i+1].score
                    for i in range(len(first) - 1)
                ))

    def test_topk_competition_and_high_ambiguity_safe_reconstruction(self):
        tokenizer = BoundedCompoundTokenizer(
            {"skogs": 7, "skog": 20, "väg": 31,
             "arbete": 50, "arbets": 4, "plats": 12,
             "tele": 80, "fon": 100, "telefon": 3},
            max_parts=6,
        )
        for word in ("skogsväg", "arbetsplats", "telefon", "nonsens"):
            decisions = [tokenizer.decide(word, top_k=k) for k in (1,3,8,16)]
            for decision in decisions:
                self.assertTrue(decision.safe.verify_round_trip())
                self.assertTrue(decision.suggested.verify_round_trip())
                self.assertTrue(all(x.verify_round_trip() for x in decision.alternatives))
            self.assertEqual(decisions[0].alternatives,
                             decisions[-1].alternatives[:1])
            self.assertEqual(decisions[1].alternatives,
                             decisions[-1].alternatives[:3])
        self.assertTrue(tokenizer.decide("telefon").abstained)

    def test_known_words_still_protected_across_route_depths(self):
        tokenizer = BoundedCompoundTokenizer({
            "foo": 500, "bar": 500, "foobar": 1,
            "fo": 10, "obar": 10,
        })
        encode = lambda surface: list(surface.encode("utf-8"))
        decode = lambda ids: bytes(ids).decode("utf-8")
        snapshot = prepare_compound(tokenizer, "foobar")
        for k in (1, 3, 8, 16):
            route = route_word("foobar", tokenizer, encode, decode, top_k=k)
            self.assertEqual(route.source, "whole")
            self.assertEqual(route.reason, "known_word_protected")
            self.assertTrue(route.lexical_collision)
            self.assertTrue(route.protected_known_word)
            self.assertEqual(route.decision,
                             snapshot.decision_top_k(k))

    def test_random_small_lexicons_remain_valid_and_reproducible(self):
        rng = random.Random(27027)
        words = ("a", "b", "c")
        for _ in range(16):
            vocabulary = {}
            for i in range(14):
                word = "".join(rng.choices(words, k=rng.randrange(2, 6)))
                vocabulary[word] = rng.randrange(1, 50)
            tokenizer = BoundedCompoundTokenizer(
                vocabulary, max_parts=4,
                split_penalty=0.1, whole_bonus=0.2,
            )
            for _ in range(15):
                word = "".join(rng.choices(words, k=rng.randrange(2, 14)))
                for k in (1, 3, 8):
                    output = tokenizer.analyze(word, top_k=k)
                    self.assertTrue(all(x.verify_round_trip() for x in output))
                    self.assertEqual(output, tokenizer.analyze(word, top_k=k))
                    self.assertTrue(all(math.isfinite(x.score) for x in output))

    def test_compiled_routes_accept_opt_in_splitter(self):
        from tokenizer_engine.compiled_route_depths import compile_route_depths
        from tokenizer_engine.compound_routing import route_word

        tokenizer = BoundedCompoundTokenizer(
            {"skog": 20, "skogs": 8, "väg": 15},
        )
        word = "skogsväg"
        encode = lambda surface: list(surface.encode("utf-8"))
        decode = lambda ids: bytes(ids).decode("utf-8")
        snapshot = prepare_compound(tokenizer, word)
        compiled = compile_route_depths(
            snapshot, encode, decode, depths=(1, 3, 8, 16)
        )
        for top_k in (1, 3, 8, 16):
            direct = route_word(
                word, tokenizer, encode, decode, top_k=top_k
            )
            self.assertEqual(asdict(compiled.route(top_k)), asdict(direct))
            self.assertEqual(bytes(compiled.route(top_k).ids), word.encode())

    def test_opt_in_retains_single_lexicon_source_scan_per_word(self):
        class Counted(BoundedCompoundTokenizer):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.scans = []

            def _edges(self, word, offset):
                self.scans.append((word, offset))
                return super()._edges(word, offset)

        tokenizer = Counted({"skog": 20, "väg": 15, "skogs": 8})
        word = "skogsväg"
        tokenizer.analyze(word, top_k=16)
        self.assertEqual(tokenizer.scans, [(word, i) for i in range(len(word))])

    def test_unicode_nul_and_invalid_inputs_preserved(self):
        tokenizer = BoundedCompoundTokenizer(
            {"snö": 30, "väg": 20, "åker": 12, "hus": 18},
        )
        for word in ("snöväg", "åkerhus", "🐎", "å\x00🐎", ""):
            for k in (1, 3, 16):
                analyses = tokenizer.analyze(word, top_k=k)
                self.assertTrue(all(x.verify_round_trip() for x in analyses))
        self.assertEqual(tokenizer.analyze("snöväg")[0].byte_boundaries, (4,))
        for k in (0, -1, 17, True):
            with self.assertRaises(ValueError):
                tokenizer.analyze("snöväg", top_k=k)
        with self.assertRaises(ValueError):
            tokenizer.analyze("\ud800")


def asdict_list(values):
    return [asdict(x) for x in values]


if __name__ == "__main__":
    unittest.main()
