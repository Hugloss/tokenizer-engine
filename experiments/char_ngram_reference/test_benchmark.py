"""Frozen CHARREF001 source-integrity and negative-result replay tests."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.char_ngram_reference import benchmark as bench


class FrozenCharNgramBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.held = bench.load_fixed()

    def test_exact_frozen_source_and_denominator(self):
        self.assertEqual(len(self.train), 16)
        self.assertEqual(len(self.held), 24)
        self.assertEqual(sum(r["label"] is None for r in self.held), 4)
        self.assertFalse({r["group"] for r in self.train} & {r["group"] for r in self.held})

    def test_partial_compound_ngrams_overlap_without_implicit_synonyms(self):
        compound = bench.character_features("axialkullager", fold_case=False)
        base = bench.character_features("kullager", fold_case=False)
        self.assertTrue(compound & base)
        self.assertNotEqual(compound, base)
        self.assertFalse(bench.character_features("", fold_case=True))
        self.assertNotIn("b c", bench.character_features("ab cd", fold_case=True))

    def test_preserve_exact_part_unit_case(self):
        lower = bench.character_features("10mF", fold_case=False)
        upper = bench.character_features("10MF", fold_case=False)
        self.assertNotEqual(lower, upper)
        self.assertEqual(bench.character_features("10mF", fold_case=True),
                         bench.character_features("10MF", fold_case=True))
        with self.assertRaises((UnicodeError, ValueError)):
            bench.character_features("\ud800", fold_case=True)

    def test_only_training_document_frequency_controls_reference(self):
        domain = tuple(r for r in self.train if r["domain"] == "sni_activity")
        ref = bench._fitted(domain, fold_case=True)
        reversed_fit = bench._fitted(tuple(reversed(domain)), fold_case=True)
        self.assertEqual(ref[:2], reversed_fit[:2])
        self.assertEqual(set(ref[2]), set(reversed_fit[2]))
        target = "konditori helt nytt ord"
        prediction = bench._predict(target, fold_case=True, fitted=ref)
        mutated_validation = self.held + ({"id": "new", "text": target,
                                           "label": None, "group": "new",
                                           "domain": "sni_activity", "phenomenon": "underspecified"},)
        self.assertEqual(ref, bench._fitted(domain, fold_case=True))
        self.assertEqual(bench._predict(target, fold_case=True, fitted=ref), prediction)
        self.assertEqual(len(mutated_validation), 25)

    def test_evaluator_fits_only_frozen_train_rows(self):
        owned = {row["id"] for row in self.train}
        original_fit = bench._fitted
        called = []

        def checked(rows, *, fold_case):
            self.assertTrue(all(row["id"] in owned for row in rows))
            called.append((len(rows), fold_case))
            return original_fit(rows, fold_case=fold_case)

        with patch.object(bench, "_fitted", checked):
            bench.evaluate(self.train, self.held)
        self.assertEqual(called, [(8, True), (8, False)])

    def test_correct_positive_and_frozen_negative_abstention_controls(self):
        metrics = bench.evaluate(self.train, self.held)
        self.assertEqual(metrics["status"], "authored_synthetic_only")
        for domain in bench.DOMAIN_CASEFOLD:
            row = metrics["domains"][domain]
            self.assertEqual((row["train_n"], row["validation_n"]), (8, 12))
            self.assertEqual(row["correct"], 10)
            self.assertEqual(row["clear_top1"], 1)
            self.assertEqual(row["macro_top1"], 1)
            self.assertEqual(row["clear_coverage"], 1)
            self.assertEqual(row["abstention_accuracy"], 0)
            self.assertEqual(row["failures_by_phenomenon"], {"underspecified": 2})

    def test_archived_public_aggregate_receipt_replays_exactly(self):
        receipt = json.loads((Path(bench.__file__).with_name(
            "RECEIPT_CHARREF001.json")).read_text(encoding="utf-8"))
        self.assertEqual(receipt, bench.evaluate(self.train, self.held))
        self.assertEqual(set(receipt["domains"]), set(bench.DOMAIN_CASEFOLD))

    def test_permutation_and_hash_stability(self):
        expected = bench.evaluate(self.train, self.held)
        self.assertEqual(expected, bench.evaluate(tuple(reversed(self.train)),
                                                  tuple(reversed(self.held))))

    def test_no_private_text_or_label_names_exported_in_scores(self):
        scores = json.dumps(bench.evaluate(self.train, self.held), ensure_ascii=False)
        self.assertNotIn("vattenledningar", scores)
        self.assertNotIn("bränslefilter", scores)
        self.assertNotIn("plumbing", scores)
        self.assertNotIn("bearing", scores)

    def test_corrupted_public_fixture_refused_before_scoring(self):
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work)
            for name in bench.EXPECTED_SHA256:
                (dest / name).write_bytes((bench.ROOT / name).read_bytes())
            with patch.object(bench, "ROOT", dest):
                file = dest / "validation.jsonl"
                file.write_bytes(file.read_bytes() + b"\n")
                with self.assertRaisesRegex(ValueError, "source identity differs"):
                    bench.load_fixed()

    def test_no_evidence_abstains_and_wrong_parameter_types_fail(self):
        baseline = bench._fitted(({"label": "alpha", "text": "kullager"},), fold_case=False)
        self.assertIsNone(bench._predict("", fold_case=False, fitted=baseline))
        with self.assertRaises(ValueError):
            bench.character_features(12, fold_case=False)
        with self.assertRaises(ValueError):
            bench.character_features("valid", fold_case=1)
        with self.assertRaises(ValueError):
            bench._fitted((), fold_case=True)


if __name__ == "__main__":
    unittest.main()
