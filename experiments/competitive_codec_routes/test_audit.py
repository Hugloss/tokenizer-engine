"""EXP024 synthetic receipt corruption controls; no trained SentencePiece needed."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import audit

FIXTURE = audit.ROOT / "experiments" / "compound_lattice"
sys.path.insert(0, str(FIXTURE))
from fixture import make_fixture  # noqa: E402


def sample_receipt():
    lexicon, splits = make_fixture()
    assert len(lexicon) == 37 and (len(splits["validation"]), len(splits["test"])) == (98, 93)
    models = []
    for family, cap, policy in audit.GRID:
        per_word = []
        by_split = {}
        for name in ("validation", "test"):
            source = splits[name]
            records = []
            for index, row in enumerate(source):
                # Produce exact fake lengths with known BPE512 historical totals.
                whole = 3 if name == "test" and index < 12 else 2
                adaptive = (
                    3 if name == "test" and index < 5
                    else 2
                )
                if policy == "raw":
                    adaptive = whole
                record = {
                    "source_id": row.source_id, "word": row.word,
                    "group": row.group, "split": name,
                    "n_bytes": len(row.word.encode("utf-8")),
                    "whole": whole, "exp012_adaptive": adaptive,
                    "exp012_source": "whole" if adaptive == whole else "components",
                    "route_k1": whole, "route_k3": whole, "route_k16": whole,
                    "selected_k1": "whole", "selected_k16": "whole",
                    "saved_k1": 0, "saved_k16": 0,
                    "source_whole_protected": row.group == "known_simplex",
                    "candidate_outcomes": {"whole": 1},
                    "known_simplex": row.group == "known_simplex",
                    "whole_exact": True, "adaptive_exact": True,
                    "all_direct_compiled_equal": True,
                    "all_route_decodes_exact": True,
                    "plan_physical_encoder": 2, "plan_physical_decoder": 1,
                    "unknown_whole_ids": 0, "unknown_route_ids": 0,
                }
                records.append(record)
            by_split[name] = {
                "n": len(records),
                "route_signature_sha256": "a" * 64,
                "stats": audit.aggregate(records),
            }
            per_word.extend(records)
        test_stats = by_split["test"]["stats"]
        timings = []
        for mode, arms in (("cold", ["codec_only", "one_shot"]),
                           ("repeat", ["multi_direct", "multi_compiled"])):
            pairs = []
            for i in range(9):
                pairs.append({
                    "pair": i,
                    "order": arms if i % 2 == 0 else list(reversed(arms)),
                    "left_ns": (1000 if mode == "cold" else 9000) + i * 10,
                    "right_ns": (5000 if mode == "cold" else 7000) + i * 10,
                    "left_tokens_or_savings": test_stats["whole_tokens"] if mode == "cold" else 0,
                    "right_tokens_or_savings": test_stats["route_k3_tokens"] if mode == "cold" else 0,
                })
            left = sorted(pair["left_ns"] for pair in pairs)[4]
            right = sorted(pair["right_ns"] for pair in pairs)[4]
            timings.append({
                "name": mode, "arms": arms,
                "observations": pairs,
                "observations_sha256": hashlib.sha256(json.dumps(
                    pairs, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                "median_left_ns": left, "median_right_ns": right,
                "median_speedup_left_over_right": left / right,
                "ratio_greater_than_one": left > right,
            })
        models.append({
            "model": {
                "family": family, "requested_cap": cap, "policy": policy,
                "realized_vocab": cap, "model_sha256": "b" * 64,
                "canonical_model_sha256": "c" * 64, "training_sha256":
                ("d" if policy == "raw" else "e") * 64,
                "exposure": {"original_utf8_bytes": 11366},
                "trainer_options": {
                    "model_type": family, "vocab_size": cap,
                    "byte_fallback": True, "normalization_rule_name": "identity",
                    "add_dummy_prefix": False, "remove_extra_whitespaces": False,
                    "split_by_whitespace": False, "num_threads": 2,
                },
            }, "per_word": per_word,
            "splits": by_split, "timings": timings,
        })
    return {
        "schema_version": 1, "experiment": "EXP024",
        "environment": {
            "cpu_affinity": [0, 1], "hashseed": "0",
            "timing_unit": "nanoseconds", "sentencepiece": "0.2.1",
        },
        "workload": {
            "lexicon_size": 37,
            "train": 122, "validation": 98, "test": 93,
            "model_grid": [list(x) for x in audit.GRID],
            "depths": [1, 3, 8, 16], "paired_rounds": 9,
            "real_swedish_gold": False,
        },
        "source_sha256": {
            p: hashlib.sha256((audit.ROOT / p).read_bytes()).hexdigest()
            for p in audit.SOURCES
        },
        "models": models,
    }


class MutationControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = sample_receipt()

    def reject(self, action, error):
        modified = copy.deepcopy(self.good)
        action(modified)
        with self.assertRaisesRegex(ValueError, error):
            audit.audit_receipt(modified, check_sources=False)

    def test_completed_six_model_fixture_and_negative_cold(self):
        results = audit.audit_receipt(self.good)
        self.assertEqual(len(results), 6)
        self.assertEqual(results["bpe:512:raw"]["test"]["whole_tokens"], 198)
        self.assertEqual(results["bpe:512:hybrid"]["test"]["exp012_adaptive_tokens"], 191)

    def test_missing_model_arm(self):
        self.reject(lambda x: x["models"].pop(), "six complete")

    def test_forged_test_outcome(self):
        self.reject(lambda x: x["models"][2]["per_word"][-1].update(
            route_k16=1), "token monotonicity")

    def test_hidden_source_id_rename(self):
        self.reject(lambda x: x["models"][0]["per_word"][0].update(
            source_id="publisher-original-id"), "source identity")

    def test_split_leakage(self):
        self.reject(lambda x: x["models"][0]["per_word"][0].update(
            split="test"), "held-out row split leakage|split summaries")

    def test_corrupted_nonmedian_timing(self):
        self.reject(lambda x: x["models"][0]["timings"][0]["observations"][1].update(
            right_ns=999999), "raw timing pair changed")

    def test_fabricated_positive_cold_label(self):
        self.reject(lambda x: x["models"][0]["timings"][0].update(
            ratio_greater_than_one=True), "fabricated latency")

    def test_unknown_token_count_negative(self):
        self.reject(lambda x: x["models"][0]["per_word"][0].update(
            unknown_route_ids=-1), "route count")

    def test_protected_known_word_forced_compound(self):
        def mutate(x):
            row = next(r for r in x["models"][0]["per_word"] if r["known_simplex"])
            row["selected_k16"] = "compound"
        self.reject(mutate, "token count inconsistent|known complete-word protection")

    def test_source_hash_corruption(self):
        bad = copy.deepcopy(self.good)
        bad["source_sha256"]["experiments/competitive_codec_routes/benchmark.py"] = "e" * 64
        with self.assertRaisesRegex(ValueError, "source SHA mismatch"):
            audit.audit_receipt(bad)

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as d:
            filename = Path(d) / "duplicate.json"
            filename.write_text('{"experiment":"EXP024","experiment":"EXP023"}')
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                audit.read_receipt(filename)


if __name__ == "__main__":
    unittest.main()
