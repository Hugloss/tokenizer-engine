"""Independent auditor mutation tests: authored receipts, no SentencePiece fit."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import audit


def fixture_case(cold=False):
    count = 313 if cold else 1252
    arms = ("direct", "compiled") if cold else ("direct", "session", "compiled")
    base = {
        "route_calls": count,
        "exact_routes": count,
        "route_signature_sha256": "a" * 64,
        "logical_encoder": count * 2,
        "logical_decoder": count,
        "tokens_saved": 0,
        "selected": {"whole": count},
        "candidate_outcomes": {"whole": count},
    }
    pre = {}
    for arm in arms:
        pre[arm] = {
            **base, "arm": arm,
            "physical_encoder": count * 2 if (arm == "direct" or cold) else count,
            "physical_decoder": count if (arm == "direct" or cold) else count // 2,
        }
    raw = []
    for i in range(9):
        order = list(arms[i % len(arms):] + arms[:i % len(arms)])
        row = {"pair": i, "order": order}
        for arm in arms:
            row[arm + "_ns"] = {
                "direct": 1000 if not cold else 500,
                "session": 800,
                "compiled": 700 if not cold else 900,
            }[arm] + i * 10
        raw.append(row)
    medians = {arm + "_ns": sorted(x[arm + "_ns"] for x in raw)[4] for arm in arms}
    speed = medians["direct_ns"] / medians["compiled_ns"]
    return {
        "name": "cold_k3" if cold else "repeat_k1_3_8_16",
        "arms": list(arms), "decisions_per_arm": count,
        "preflight": pre, "timings": raw,
        "timings_sha256": hashlib.sha256(json.dumps(
            raw, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "median_ns": medians, "direct_over_compiled": speed,
        "direct_over_session": (
            medians["direct_ns"] / medians["session_ns"] if not cold else None
        ),
        "passes_1_05x_compiled_gate": speed > 1.05,
    }


def good_receipt():
    models = []
    for family in audit.FAMILIES:
        models.append({
            "model": {
                "family": family, "requested_vocab": 512,
                "realized_vocab": 400, "model_sha256": "b" * 64,
                "canonical_model_sha256": "c" * 64,
                "training_sha256": "d" * 64,
                "trainer_options": {
                    "model_type": family, "vocab_size": 512,
                    "byte_fallback": True, "normalization_rule_name": "identity",
                    "add_dummy_prefix": False, "remove_extra_whitespaces": False,
                    "hard_vocab_limit": False, "num_threads": 2,
                },
            },
            "scenarios": [fixture_case(), fixture_case(cold=True)],
        })
    return {
        "schema_version": 1, "experiment": "EXP023",
        "environment": {
            "cpu_affinity": [0, 1], "hashseed": "0",
            "timing_unit": "nanoseconds", "sentencepiece": "0.2.1",
        },
        "workload": {
            "word_count": 313, "root_count": 37,
            "depths": [1, 3, 8, 16], "paired_rounds": 9,
            "model_training_outside_timing": True,
            "lexical_analysis_outside_timing": True,
            "real_swedish_gold": False,
        },
        "source_sha256": {
            p: hashlib.sha256((audit.ROOT / p).read_bytes()).hexdigest()
            for p in audit.SOURCES
        },
        "results": models,
    }


class MutationControls(unittest.TestCase):
    def setUp(self):
        self.good = good_receipt()

    def reject(self, change, reason):
        bad = copy.deepcopy(self.good)
        change(bad)
        with self.assertRaisesRegex(ValueError, reason):
            audit.audit_receipt(bad, check_sources=False)

    def test_complete_repeated_and_regressed_cold(self):
        result = audit.audit_receipt(self.good)
        self.assertEqual(len(result), 4)
        self.assertTrue(result["bpe:repeat_k1_3_8_16"]["passes_gate"])
        self.assertFalse(result["unigram:cold_k3"]["passes_gate"])

    def test_missing_cold_control(self):
        self.reject(lambda x: x["results"][0]["scenarios"].pop(), "preserve cold")

    def test_wrong_trainer_family(self):
        self.reject(lambda x: x["results"][1]["model"]["trainer_options"].update(
            model_type="bpe"), "trainer controls")

    def test_mismatched_training_source(self):
        self.reject(lambda x: x["results"][1]["model"].update(
            training_sha256="e" * 64), "different training bytes")

    def test_complete_route_identity_not_merely_id_lengths(self):
        self.reject(lambda x: x["results"][0]["scenarios"][0]["preflight"]
                    ["compiled"].update(route_signature_sha256="f" * 64),
                    "public output changed")

    def test_corrupted_nonmedian_pair_rejected(self):
        self.reject(lambda x: x["results"][0]["scenarios"][0]["timings"]
                    [1].update(compiled_ns=9999), "raw timing pair changed")

    def test_missing_triplet_arm_rejected(self):
        self.reject(lambda x: x["results"][1]["scenarios"][0]
                    ["preflight"].pop("session"), "missing exact output")

    def test_false_cold_win_rejected(self):
        self.reject(lambda x: x["results"][0]["scenarios"][1]
                    .update(passes_1_05x_compiled_gate=True), "fabricated speedup")

    def test_source_file_hash_corruption_rejected(self):
        bad = copy.deepcopy(self.good)
        bad["source_sha256"]["src/tokenizer_engine/compiled_route_depths.py"] = "e" * 64
        with self.assertRaisesRegex(ValueError, "source SHA256 mismatch"):
            audit.audit_receipt(bad)

    def test_duplicate_json_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "dup.json"
            path.write_text('{"experiment":"EXP023","experiment":"EXP022"}')
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                audit.read_receipt(path)

    def test_wrong_timing_rotation_rejected(self):
        self.reject(lambda x: x["results"][0]["scenarios"][0]["timings"]
                    [1].update(order=["direct", "session", "compiled"]),
                    "arm timing or order")


if __name__ == "__main__":
    unittest.main()
