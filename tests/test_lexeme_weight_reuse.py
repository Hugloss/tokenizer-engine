"""EXP026: freeze/share lexical log weights without changing scoring semantics."""

import math
import unittest
from unittest.mock import patch

from tokenizer_engine.compounds import CompoundTokenizer


class LexemeLogWeightTests(unittest.TestCase):
    def test_public_scoring_evidence_is_read_only_and_exact(self):
        lexicon = {"skog": 20, "väg": 15, "arbete": 7, "plats": 100}
        tokenizer = CompoundTokenizer(lexicon)
        weights = tokenizer.lexeme_log_weights
        self.assertEqual(dict(weights), dict(tokenizer.lexeme_log_weights))
        self.assertEqual(set(weights), set(lexicon))
        for word, frequency in lexicon.items():
            self.assertEqual(weights[word], math.log1p(float(frequency)))
        with self.assertRaises(TypeError):
            weights["skog"] = 0.0
        with self.assertRaises(TypeError):
            weights["extra"] = 1.0
        lexicon["skog"] = 9999
        self.assertEqual(weights["skog"], math.log1p(20.0))

    def test_lazy_public_scoring_evidence_is_computed_only_when_requested(self):
        lexicon = {
            "skog": 20, "väg": 10, "skogs": 4,
            "arbete": 35, "plats": 20, "telefon": 3,
            "tele": 80, "fon": 100, "hund": 10, "hus": 25,
        }
        original = math.log1p
        with patch("tokenizer_engine.compounds.math.log1p", wraps=original) as spy:
            tokenizer = CompoundTokenizer(lexicon, allow_e=True)
            self.assertEqual(spy.call_count, 0)  # No eager new cache cost.
            evidence = tokenizer.lexeme_log_weights
            self.assertEqual(spy.call_count, len(lexicon))
            spy.reset_mock()
            self.assertEqual(dict(evidence), dict(tokenizer.lexeme_log_weights))
            self.assertEqual(spy.call_count, 0)  # Reuse derived terms.
            # The original default DP deliberately remains unchanged.
            tokenizer.analyze("skogsväg", top_k=16)
            self.assertGreater(spy.call_count, 0)

    def test_pickle_round_trip_retains_cached_scores(self):
        import pickle

        tokenizer = CompoundTokenizer({"skog": 20, "väg": 10, "arbete": 7})
        before = tokenizer.decide("skogsväg", top_k=16)
        # Both untouched and explicitly compiled tokenizer objects stay pickleable.
        cold_restored = pickle.loads(pickle.dumps(tokenizer))
        self.assertEqual(cold_restored.decide("skogsväg", top_k=16), before)
        _ = tokenizer.lexeme_log_weights
        restored = pickle.loads(pickle.dumps(tokenizer))
        self.assertEqual(dict(tokenizer.lexeme_log_weights),
                         dict(restored.lexeme_log_weights))
        self.assertEqual(restored.decide("skogsväg", top_k=16), before)
        with self.assertRaises(TypeError):
            restored.lexeme_log_weights["skog"] = -1

    def test_surface_variants_share_the_original_weight(self):
        tokenizer = CompoundTokenizer(
            {"arbete": 9, "plats": 11, "hund": 4, "hus": 7},
            allow_e=True, allow_drop_e_s=True,
        )
        for word in ("arbetsplats", "hundehus", "arbetesplats"):
            for start in range(len(word)):
                for _, entry in tokenizer._edges(word, start):
                    self.assertEqual(
                        math.log1p(entry.frequency),
                        tokenizer.lexeme_log_weights[entry.lexeme],
                    )

    def test_ranking_score_and_collision_controls_are_preserved(self):
        tokenizer = CompoundTokenizer(
            {"klava": 1000, "trana": 1000, "klavatrana": 1,
             "aa": 4, "aaa": 4, "aaaa": 4},
            max_parts=6, split_penalty=0.0, whole_bonus=0.0,
        )
        for word in ("klavatrana", "a" * 22, "a" * 25, "unknown"):
            for top_k in (1, 3, 8, 16):
                decision = tokenizer.decide(word, top_k=top_k)
                self.assertEqual(decision.alternatives,
                                 tokenizer.analyze(word, top_k=16)[:top_k])
                self.assertEqual(decision.suggested,
                                 tokenizer.analyze(word, top_k=16)[0])
                for candidate in decision.alternatives:
                    self.assertTrue(candidate.verify_round_trip())
                    if candidate.status == "recognized":
                        expected = 0.0
                        for number, piece in enumerate(candidate.pieces):
                            expected += math.log1p(
                                {"klava": 1000, "trana": 1000,
                                 "klavatrana": 1, "aa": 4,
                                 "aaa": 4, "aaaa": 4}[piece.lexeme])
                            if number == 0 and len(candidate.pieces) == 1:
                                expected += tokenizer.whole_bonus
                        self.assertEqual(candidate.score, expected)
        self.assertTrue(tokenizer.decide("klavatrana").abstained)


    def test_existing_shallow_decision_still_uses_original_full_beam(self):
        class ObservedTokenizer(CompoundTokenizer):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.requests = []

            def analyze(self, word, *, top_k=1):
                self.requests.append(top_k)
                return super().analyze(word, top_k=top_k)

        tokenizer = ObservedTokenizer({"aa": 20, "aaaa": 12}, max_parts=6)
        for k in (1, 3, 8, 16):
            tokenizer.decide("a" * 24, top_k=k)
        self.assertEqual(tokenizer.requests, [16, 16, 16, 16])

    def test_one_shot_and_snapshot_use_identical_lexical_rank_prefix(self):
        from dataclasses import asdict
        from tokenizer_engine.compound_routing import route_word, route_decision
        from tokenizer_engine.compound_snapshot import prepare_compound

        splitter = CompoundTokenizer(
            {"aa": 30, "aaa": 20, "aaaa": 25,
             "skog": 20, "väg": 15, "snö": 18,
             "telefon": 2, "tele": 40, "fon": 50},
            max_parts=6, split_penalty=0.0, whole_bonus=0.0,
        )
        encode = lambda surface: list(surface.encode("utf-8"))
        decode = lambda ids: bytes(ids).decode("utf-8")
        for word in ("a" * 24, "skogsväg", "snöväg", "telefon", "", "🐎"):
            snapshot = prepare_compound(splitter, word)
            for k in (1, 3, 8, 16):
                one_shot = route_word(word, splitter, encode, decode, top_k=k)
                reused = route_decision(
                    snapshot.decision_top_k(k), encode, decode
                )
                self.assertEqual(asdict(one_shot), asdict(reused))


if __name__ == "__main__":
    unittest.main()
