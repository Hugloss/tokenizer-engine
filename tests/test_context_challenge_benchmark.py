"""Focused, fully authored contextual benchmark and private-output controls."""

import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from benchmarks.context_challenges import benchmark as bench


class ContextChallengeBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with bench.PUBLIC_CASES.open(encoding="utf-8") as source:
            cls.cases = bench.load_cases(source)

    def test_authored_corpus_covers_repeated_senses_compounds_and_abstention(self):
        self.assertGreaterEqual(len(self.cases), 50)
        phenomena = {c["phenomenon"] for c in self.cases}
        self.assertTrue({"polysemy", "idiom", "compound", "negation", "coreference", "underspecified"} <= phenomena)
        self.assertGreaterEqual(sum(c["gold_sense"] is None for c in self.cases), 8)
        self.assertTrue(any(c["language"] == "en" for c in self.cases))
        double = [c for c in self.cases if c["id"] in ("sv-bila-03", "sv-bila-04")]
        self.assertEqual(len(double), 2)
        self.assertEqual(double[0]["text"], double[1]["text"])
        self.assertNotEqual(double[0]["occurrence"], double[1]["occurrence"])
        self.assertNotEqual(double[0]["gold_sense"], double[1]["gold_sense"])

    def test_all_gold_scores_full_accuracy_and_group_consistency(self):
        predictions = {c["id"]: c["gold_sense"] for c in self.cases}
        report = bench.score(self.cases, predictions, private=False)
        self.assertEqual(report["n"], len(self.cases))
        self.assertEqual(report["exact_accuracy"], 1.0)
        self.assertEqual(report["unambiguous_coverage"], 1.0)
        self.assertEqual(report["abstention_accuracy"], 1.0)
        self.assertGreater(report["contrast_groups"], 5)
        self.assertEqual(report["contrast_groups"], report["contrast_groups_exact"])

    def test_abstain_all_is_not_good_semantic_accuracy(self):
        predictions = {c["id"]: None for c in self.cases}
        report = bench.score(self.cases, predictions, private=False)
        self.assertEqual(report["unambiguous_coverage"], 0)
        self.assertIsNone(report["selective_accuracy"])
        self.assertEqual(report["unambiguous_accuracy"], 0)
        self.assertEqual(report["abstention_accuracy"], 1)
        self.assertLess(report["exact_accuracy"], 0.3)

    def test_prediction_validation_fails_closed_for_missing_extra_and_duplicate(self):
        ids = {c["id"] for c in self.cases}
        only_one = json.dumps({"id": self.cases[0]["id"], "predicted_sense": None}) + "\n"
        with self.assertRaisesRegex(ValueError, "exactly cover"):
            bench.load_predictions(io.StringIO(only_one), ids)
        with self.assertRaisesRegex(ValueError, "unknown or duplicated"):
            bench.load_predictions(io.StringIO(only_one * 2), ids)
        with self.assertRaisesRegex(ValueError, "unknown or duplicated"):
            bench.load_predictions(io.StringIO('{"id":"unknown","predicted_sense":null}\n'), ids)
        with self.assertRaisesRegex(ValueError, "invalid predicted label"):
            bench.load_predictions(io.StringIO(json.dumps({"id": self.cases[0]["id"],
                                                         "predicted_sense": "not a sense"}) + "\n"), ids)

    def test_annotation_forgery_duplicate_ids_and_wrong_focus_rejected(self):
        case = dict(self.cases[0])
        case["occurrence"] = 999
        with self.assertRaisesRegex(ValueError, "focus word occurrence"):
            bench.load_cases(io.StringIO(json.dumps(case, ensure_ascii=False)))
        valid = dict(self.cases[0])
        with self.assertRaisesRegex(ValueError, "duplicate case identifier"):
            bench.load_cases(io.StringIO("\n".join(json.dumps(valid, ensure_ascii=False) for _ in range(2))))
        bad = dict(self.cases[0], phenomenon="underspecified")
        with self.assertRaisesRegex(ValueError, "require abstention"):
            bench.load_cases(io.StringIO(json.dumps(bad, ensure_ascii=False)))

    def test_private_integrity_does_not_log_private_text_or_identifiers(self):
        secret = "HEMLIG FRÅGA: Vad betyder rädd för att göra bort sig? 🐎"
        with patch("sys.stdin", io.StringIO(json.dumps({"text": secret}, ensure_ascii=False) + "\n")):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = bench.run(["integrity", "--private", "--cases", "-"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(out.getvalue()), {"status": "pass", "checked": 1})
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn(secret, out.getvalue())

    def test_private_failure_returns_generic_error_without_trace_or_text(self):
        secret = "HEMLIG FRÅGA 🔒"
        malformed = json.dumps({"text": secret + "\ud800"}) + "\n"
        with patch("sys.stdin", io.StringIO(malformed)):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = bench.run(["integrity", "--private", "--cases", "-"])
        self.assertEqual(status, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "private benchmark rejected input\n")
        self.assertNotIn("HEMLIG", err.getvalue())

    def test_private_custom_gold_score_does_not_emit_case_ids_or_text(self):
        records = [dict(c) for c in self.cases]
        records[0]["text"] = "Det är privat när vi bilade under renoveringen."
        with tempfile.TemporaryDirectory() as work:
            cases_path = Path(work) / "private_cases.jsonl"
            predictions_path = Path(work) / "private_predictions.jsonl"
            cases_path.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in records) + "\n", encoding="utf-8")
            predictions_path.write_text("\n".join(json.dumps({"id": c["id"],
                                                             "predicted_sense": c["gold_sense"]})
                                                 for c in records) + "\n", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = bench.run(["score", "--private", "--cases", str(cases_path),
                                    "--predictions", str(predictions_path)])
            self.assertEqual(status, 0, err.getvalue())
            report = json.loads(out.getvalue())
            self.assertEqual(report["exact_accuracy"], 1)
            self.assertNotIn("contrast_groups", report)
            self.assertNotIn("HEMLIG", out.getvalue())
            self.assertNotIn(records[0]["id"], out.getvalue())
            self.assertNotIn(records[0]["text"], out.getvalue())
            self.assertEqual(err.getvalue(), "")

    def test_byte_offsets_multibyte_nul_and_grapheme_stress(self):
        for text in ("Åsa såg 🐎 och 🦊.", "Långtext\x00vid sidan", "Cafe\u0301 är inte NFC.", "日本語 😀\u200d💻"):
            bench._text_integrity(text)
        with self.assertRaisesRegex(ValueError, "lone surrogate"):
            bench._text_integrity("\ud800")


if __name__ == "__main__":
    unittest.main()
