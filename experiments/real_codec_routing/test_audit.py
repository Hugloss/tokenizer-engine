"""EXP021 auditor mutation controls; no model fit or network is required."""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import tempfile
import unittest

import audit


def case(name, cold):
    count = 313 if cold else 1252
    logical_enc, logical_dec = count * 2, count
    saved = 0
    base = {
        "route_calls": count, "chosen_exact": count,
        "saved_tokens": saved,
        "signature_sha256": "a" * 64,
        "selected": {"whole": count},
        "candidate_outcomes": {"whole": count},
    }
    direct = copy.deepcopy(base)
    direct["calls"] = {
        "encoder": logical_enc, "decoder": logical_dec,
        "encoder_cache_hits": 0, "decoder_cache_hits": 0,
        "skipped": 0, "logical_encoder": logical_enc,
        "logical_decoder": logical_dec,
    }
    reused = copy.deepcopy(base)
    reused["calls"] = {
        "encoder": logical_enc if cold else count,
        "decoder": logical_dec if cold else count // 2,
        "encoder_cache_hits": 0 if cold else count,
        "decoder_cache_hits": 0 if cold else count - count // 2,
        "skipped": 0, "logical_encoder": logical_enc,
        "logical_decoder": logical_dec,
    }
    pairs = []
    for i in range(9):
        pairs.append({
            "pair": i,
            "order": ["direct", "reuse"] if i % 2 == 0 else ["reuse", "direct"],
            "direct_ns": (100 if cold else 200) + i * 2,
            "reuse_ns": (120 if cold else 150) + i * 2,
        })
    a = statistics.median(p["direct_ns"] for p in pairs)
    b = statistics.median(p["reuse_ns"] for p in pairs)
    return {
        "name": name, "decisions_per_arm": count,
        "preflight": {"direct": direct, "reuse": reused},
        "timings": pairs,
        "raw_timings_sha256": hashlib.sha256(json.dumps(
            pairs, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "median_direct_ns": a, "median_reuse_ns": b,
        "median_speedup": a / b,
        "improved": b < a,
        "passes_provisional_1_05x_gate": a / b > 1.05,
    }


def valid_receipt():
    models = []
    for family in audit.FAMILIES:
        models.append({
            "model": {
                "family": family, "requested_vocab": 512,
                "realized_vocab": 430, "model_sha256": "b" * 64,
                "training_sha256": "c" * 64,
                "trainer_options": {
                    "model_type": family, "vocab_size": 512,
                    "byte_fallback": True, "normalization_rule_name": "identity",
                    "add_dummy_prefix": False, "remove_extra_whitespaces": False,
                    "hard_vocab_limit": False, "num_threads": 2,
                },
            },
            "scenarios": [
                case("repeat_k1_3_8_16", False),
                case("cold_k3", True),
            ],
        })
    return {
        "schema_version": 1, "experiment": "EXP021",
        "environment": {
            "python": "3.11", "sentencepiece": "0.2.1",
            "cpu_affinity": [0, 1], "hashseed": "0",
            "timing_unit": "nanoseconds",
        },
        "workload": {
            "root_count": 37, "word_count": 313,
            "depths": [1, 3, 8, 16],
            "training_repeats": 16, "training_line_count": 5045,
            "paired_rounds": 9, "requested_vocab": 512,
            "models_trained_on_synthetic_words_only": True,
            "lexical_decisions_built_once_per_word": True,
        },
        "source_sha256": {
            path: hashlib.sha256((audit.ROOT / path).read_bytes()).hexdigest()
            for path in audit.SOURCES
        },
        "results": models,
    }


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.good = valid_receipt()

    def check_rejected(self, change, reason=""):
        bad = copy.deepcopy(self.good)
        change(bad)
        with self.assertRaisesRegex(ValueError, reason):
            audit.audit_receipt(bad, check_sources=False)

    def test_complete_repeated_and_cold_negative_cases(self):
        observed = audit.audit_receipt(self.good)
        self.assertEqual(len(observed), 4)
        self.assertGreater(observed["bpe:repeat_k1_3_8_16"]["speedup"], 1)
        self.assertLess(observed["unigram:cold_k3"]["speedup"], 1)

    def test_missing_cold_control(self):
        self.check_rejected(lambda x: x["results"][0]["scenarios"].pop(), "missing cold")

    def test_model_training_mismatch(self):
        self.check_rejected(lambda x: x["results"][1]["model"].update(
            training_sha256="d" * 64), "different training")

    def test_source_hash_corruption(self):
        bad = copy.deepcopy(self.good)
        bad["source_sha256"]["src/tokenizer_engine/route_session.py"] = "d" * 64
        with self.assertRaisesRegex(ValueError, "source hash mismatch"):
            audit.audit_receipt(bad)

    def test_public_parity_digest_mismatch(self):
        self.check_rejected(lambda x: x["results"][0]["scenarios"][0]
                            ["preflight"]["reuse"].update(signature_sha256="d" * 64),
                            "differed: signature_sha256")

    def test_hidden_cache_overcount(self):
        self.check_rejected(lambda x: x["results"][0]["scenarios"][0]
                            ["preflight"]["reuse"]["calls"].update(encoder_cache_hits=3),
                            "inconsistent reuse accounting")

    def test_single_raw_timing_corruption(self):
        self.check_rejected(lambda x: x["results"][0]["scenarios"][0]
                            ["timings"][2].update(reuse_ns=9999),
                            "raw timings digest mismatch")

    def test_fabricated_positive_from_cold_negative(self):
        self.check_rejected(lambda x: x["results"][0]["scenarios"][1]
                            .update(improved=True), "outcome label mismatch")

    def test_missing_observation(self):
        self.check_rejected(lambda x: x["results"][0]["scenarios"][0]
                            ["timings"].pop(), "nine timing pairs")

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "duplicates.json"
            path.write_text('{"experiment":"EXP021","experiment":"EXP019"}')
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                audit.read_receipt(path)


if __name__ == "__main__":
    unittest.main()
