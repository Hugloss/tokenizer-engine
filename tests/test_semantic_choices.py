"""SEM001: authored semantic meaning-choice evidence and scorer integrity."""

import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from dataclasses import replace
from unittest.mock import patch

from benchmarks.semantic_choices import benchmark as bench


class SemanticChoicesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with bench.CASES.open(encoding="utf-8") as file:
            cls.cases = bench.load_cases(file)
        cls.ids = frozenset(case["id"] for case in cls.cases)
        cls.source = "0" * 64

    def test_authored_phenomena_balanced_and_no_hidden_data(self):
        self.assertEqual(len(self.cases), 36)
        self.assertEqual(len(self.ids), 36)
        for phenomenon in bench.PHENOMENA:
            examples = [x for x in self.cases if x["phenomenon"] == phenomenon]
            self.assertEqual(len(examples), 12)
            self.assertEqual(sum(x["gold_choice"] == "a" for x in examples), 5)
            self.assertEqual(sum(x["gold_choice"] == "b" for x in examples), 5)
            self.assertEqual(sum(x["gold_choice"] is None for x in examples), 2)
        self.assertEqual({x["language"] for x in self.cases}, {"sv"})

    def test_gold_oracle_is_only_a_scorer_integrity_check(self):
        # This is NOT a model performance result; this is a gold-copy oracle.
        oracle = {c["id"]: c["gold_choice"] for c in self.cases}
        report = bench.score(self.cases, oracle, source_sha256=self.source)
        self.assertEqual(report["overall"]["exact_accuracy"], 1.0)
        self.assertEqual(report["macro_exact_accuracy"], 1.0)
        self.assertEqual(report["overall"]["clear_coverage"], 1.0)
        self.assertEqual(report["overall"]["confident_errors"], 0)
        self.assertEqual(report["overall"]["abstention_correct"], 6)
        self.assertEqual(report["contrast_groups"], report["contrast_groups_exact"])
        self.assertGreaterEqual(report["contrast_groups"], 4)

    def test_label_free_baselines_must_not_look_like_accurate_models(self):
        for label in ("a", "b"):
            predictions = {c["id"]: label for c in self.cases}
            report = bench.score(self.cases, predictions, source_sha256=self.source)
            self.assertEqual(report["overall"]["correct"], 15)
            self.assertEqual(report["overall"]["exact_accuracy"], 15 / 36)
            self.assertEqual(report["overall"]["clear_coverage"], 1.0)
            self.assertEqual(report["overall"]["abstention_accuracy"], 0.0)
            self.assertEqual(report["overall"]["unsafe_selected_ambiguous"], 6)
            self.assertEqual(report["overall"]["confident_errors"], 21)
            for x in report["per_phenomenon"].values():
                self.assertEqual(x["correct"], 5)
        abstain = {c["id"]: None for c in self.cases}
        report = bench.score(self.cases, abstain, source_sha256=self.source)
        self.assertEqual(report["overall"]["correct"], 6)
        self.assertEqual(report["overall"]["exact_accuracy"], 1 / 6)
        self.assertEqual(report["overall"]["clear_coverage"], 0)
        self.assertIsNone(report["overall"]["selected_accuracy"])
        self.assertEqual(report["overall"]["abstention_accuracy"], 1)

    def test_wrong_confident_predictions_and_abstention_are_distinguished(self):
        predictions = {c["id"]: c["gold_choice"] for c in self.cases}
        clear = next(x for x in self.cases if x["gold_choice"] == "a")
        ambiguous = next(x for x in self.cases if x["gold_choice"] is None)
        predictions[clear["id"]] = "b"
        predictions[ambiguous["id"]] = "a"
        report = bench.score(self.cases, predictions, source_sha256=self.source)
        self.assertEqual(report["overall"]["correct"], 34)
        self.assertEqual(report["overall"]["wrong_selected_clear"], 1)
        self.assertEqual(report["overall"]["unsafe_selected_ambiguous"], 1)
        self.assertEqual(report["overall"]["confident_errors"], 2)
        self.assertEqual(report["overall"]["abstention_correct"], 5)
        self.assertEqual(report["overall"]["selected_accuracy"], 29 / 30)

    def test_prediction_validation_fails_for_unknown_duplicate_missing_and_extra(self):
        first = self.cases[0]["id"]
        one = json.dumps({"id": first, "predicted_choice": "a"}) + "\n"
        with self.assertRaisesRegex(ValueError, "exactly cover"):
            bench.load_predictions(io.StringIO(one), self.ids)
        with self.assertRaisesRegex(ValueError, "unknown or duplicate"):
            bench.load_predictions(io.StringIO(one * 2), self.ids)
        with self.assertRaisesRegex(ValueError, "unknown or duplicate"):
            bench.load_predictions(
                io.StringIO('{"id":"not-part-of-source","predicted_choice":"a"}\n'),
                self.ids)
        with self.assertRaisesRegex(ValueError, "invalid predicted"):
            bench.load_predictions(io.StringIO(
                json.dumps({"id": first, "predicted_choice": "unknown"}) + "\n"),
                self.ids)
        with self.assertRaisesRegex(ValueError, "schema"):
            bench.load_predictions(io.StringIO(
                json.dumps({"id": first, "predicted_choice": "a", "gold_choice": "a"}) + "\n"),
                self.ids)

    def test_corrupted_author_records_rejected(self):
        initial = self.cases[0]
        bad = (
            dict(initial, occurrence=999),
            dict(initial, occurrence=True),
            dict(initial, phenomenon="not_known"),
            dict(initial, gold_choice="c"),
            dict(initial, text=initial["text"] + "\ud800"),
            dict(initial, focus="not in source"),
            dict(initial, candidate_b=initial["candidate_a"]),
            dict(initial, id="BAD ID"),
        )
        for item in bad:
            with self.subTest(case=repr(item)[:90]):
                with self.assertRaises((ValueError, TypeError)):
                    bench._validate_case(item)
        rows = [dict(x) for x in self.cases]
        rows[1]["id"] = rows[0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate case"):
            bench.load_cases(io.StringIO("\n".join(
                json.dumps(c, ensure_ascii=False) for c in rows)))
        rows = [dict(x) for x in self.cases]
        rows[1]["gold_choice"] = "a"  # destroys preregistered 5/5/2
        with self.assertRaisesRegex(ValueError, "balance"):
            bench.load_cases(io.StringIO("\n".join(
                json.dumps(c, ensure_ascii=False) for c in rows)))
        rows = [dict(x) for x in self.cases[:-1]]
        with self.assertRaisesRegex(ValueError, "counts"):
            bench.load_cases(io.StringIO("\n".join(
                json.dumps(c, ensure_ascii=False) for c in rows)))

    def test_unicode_exact_focus_and_punctuation_spans(self):
        sample = dict(self.cases[0], text="Åsa och 🐎 hörde att: skogsvägen var lerig.",
                      focus="skogsvägen", occurrence=0)
        bench._validate_case(sample)
        sample["text"] += "\x00"
        with self.assertRaisesRegex(ValueError, "control"):
            bench._validate_case(sample)

    def test_score_requires_complete_prediction_ids_and_identity(self):
        choices = {c["id"]: "a" for c in self.cases}
        choices.pop(self.cases[0]["id"])
        with self.assertRaisesRegex(ValueError, "all fixed"):
            bench.score(self.cases, choices, source_sha256=self.source)
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            bench.score(self.cases, {c["id"]: "a" for c in self.cases},
                        source_sha256="changed")

    def test_cli_validates_and_scores_external_file_not_gold_from_predictions(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = bench.run(["validate"])
        self.assertEqual(status, 0, err.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(report["n"], 36)
        self.assertEqual(report["gold_balance_each"]["abstain"], 2)
        self.assertEqual(len(report["source_sha256"]), 64)

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = bench.run(["baselines"])
        self.assertEqual(status, 0, err.getvalue())
        baselines = json.loads(out.getvalue())["models"]
        self.assertEqual(baselines["always_a"]["overall"]["correct"], 15)
        self.assertEqual(baselines["always_b"]["overall"]["correct"], 15)
        self.assertEqual(baselines["abstain_all"]["overall"]["correct"], 6)

        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "external_predictions.jsonl"
            lines = [json.dumps({"id": case["id"], "predicted_choice": "a"})
                     for case in reversed(self.cases)]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = bench.run(["score", "--predictions", str(path)])
            self.assertEqual(status, 0, err.getvalue())
            scored = json.loads(out.getvalue())
            self.assertEqual(scored["overall"]["correct"], 15)
            self.assertEqual(scored["overall"]["abstention_correct"], 0)
            self.assertEqual(scored["source_sha256"], report["source_sha256"])
            self.assertNotIn("candidate_a", out.getvalue())
            self.assertNotIn("candidate_b", out.getvalue())

    def test_frozen_original_sha_blocks_numerically_identical_case_rewrites(self):
        expected = bench.sha256(bench.CASES.read_bytes()).hexdigest()
        self.assertEqual(expected, bench.FROZEN_CASES_SHA256)
        changed = [dict(x) for x in self.cases]
        changed[0]["text"] += " En extra mening."
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "same_denominators_but_rewritten.jsonl"
            path.write_text("\n".join(json.dumps(c, ensure_ascii=False)
                                      for c in changed) + "\n", encoding="utf-8")
            with patch.object(bench, "CASES", path):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    status = bench.run(["validate"])
                self.assertEqual(status, 2)
                self.assertEqual(out.getvalue(), "")
                self.assertIn("frozen SEM001 source identity changed", err.getvalue())

    def test_cli_rejects_wrong_mode_flag_and_json(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                bench.run(["score"])
        self.assertEqual(error.exception.code, 2)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "bad.jsonl"
            path.write_text("{bad json", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = bench.run(["score", "--predictions", str(path)])
            self.assertEqual(status, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("SEM001 input rejected", err.getvalue())


if __name__ == "__main__":
    unittest.main()
