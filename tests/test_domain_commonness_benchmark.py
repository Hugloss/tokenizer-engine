"""Frozen synthetic benchmark: inspect improvements and retain failures."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmarks.domain_commonness import benchmark as bench


class DomainBenchmarkTests(unittest.TestCase):
    def test_fixed_cohorts_and_no_cross_split_group_overlap(self):
        train, validation = bench.load()
        self.assertEqual(len(train), 16)
        self.assertEqual(len(validation), 24)
        self.assertFalse({x["id"] for x in train} & {x["id"] for x in validation})
        self.assertFalse({x["group"] for x in train} & {x["group"] for x in validation})
        self.assertEqual({x["domain"] for x in train}, set(bench.DOMAINS))
        self.assertEqual({x["phenomenon"] for x in validation},
                         {"boilerplate", "explicit_evidence", "unseen_compound",
                          "unseen_synonym", "underspecified"})

    def test_frozen_measured_diagnostic_not_real_world_accuracy(self):
        report = bench.evaluate(*bench.load())
        self.assertEqual(report["status"], "synthetic_only")
        for domain in bench.DOMAINS:
            item = report["domains"][domain]
            self.assertEqual((item["train_n"], item["validation_n"]), (8, 12))
            self.assertEqual(item["uniform"]["correct"], 9)
            self.assertEqual(item["idf"]["correct"], 10)
            self.assertEqual(item["uniform"]["abstention_accuracy"], 1)
            self.assertEqual(item["idf"]["abstention_accuracy"], 1)
            self.assertEqual(item["idf"]["failures_by_phenomenon"],
                             {"unseen_compound": 1, "unseen_synonym": 1})
            self.assertNotIn("reservdel", json.dumps(report))
            self.assertNotIn("bolaget", json.dumps(report))

    def test_training_profile_never_sees_validation_text(self):
        original_fit = bench.fit_word_commonness
        train, heldout = bench.load()
        training_text = {x["text"] for x in train}
        validated = []

        def guarded_fit(rows, **kwargs):
            consumed = tuple(rows)
            validated.append(consumed)
            self.assertTrue(set(consumed) <= training_text)
            self.assertFalse(set(consumed) & {x["text"] for x in heldout})
            return original_fit(consumed, **kwargs)

        with patch.object(bench, "fit_word_commonness", guarded_fit):
            bench.evaluate(train, heldout)
        self.assertEqual(len(validated), 2)

    def test_forged_gold_extra_file_and_duplicated_input_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name in ("train.jsonl", "validation.jsonl"):
                (root / name).write_bytes((bench.ROOT / name).read_bytes())
            with patch.object(bench, "ROOT", root):
                file = root / "validation.jsonl"
                data = file.read_text(encoding="utf-8")
                file.write_text(data + data.splitlines()[0] + "\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate or overlapping"):
                    bench.load()
                file.write_text(data, encoding="utf-8")
                rows = [json.loads(x) for x in data.splitlines()]
                rows[0]["label"] = "hidden_official_code"
                file.write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "validation label not supported"):
                    bench.load()


if __name__ == "__main__":
    unittest.main()
