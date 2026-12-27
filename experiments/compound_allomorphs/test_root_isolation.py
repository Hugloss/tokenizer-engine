"""Root-isolation diagnostic tests on authored fixtures only."""
import itertools
import json
from pathlib import Path
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import build_lexicon, normalize
from harness import make_tokenizer
from root_isolation import (IsolationError, assert_root_isolation,
                            diagnose, report, root_split_rows, threshold_losses)


def compound(a, b):
    return normalize({"surface": a + "s" + b, "segments": [
        {"form": a, "lexeme": a, "kind": "root"},
        {"form": "s", "lexeme": "s", "kind": "binding"},
        {"form": b, "lexeme": b, "kind": "root"}]})


def fixture_rows():
    stems = ["bok", "hus", "skol", "väg", "barn", "gård", "tid", "rum",
             "sol", "vind", "berg", "sjö", "skog", "stad", "land", "hav"]
    return [compound(a, b) for a, b in itertools.product(stems, stems)]


class RootIsolationTest(unittest.TestCase):
    def test_split_is_by_root_before_lexicon(self):
        rows = fixture_rows()
        train, held_out, mixed = root_split_rows(rows)
        self.assertGreater(len(train), 0)
        self.assertGreater(len(held_out), 0)
        lexicon = build_lexicon(train)
        assert_root_isolation(train, held_out, lexicon)  # must not raise
        self.assertEqual(len(train) + len(held_out) + mixed, len(rows))

    def test_negative_control_held_root_in_lexicon_fails(self):
        train, held_out, _mixed = root_split_rows(fixture_rows())
        lexicon = build_lexicon(train)
        held_root = next(iter(held_out[0]["lexemes"]))
        with self.assertRaises(IsolationError):
            assert_root_isolation(train, held_out,
                                  {**lexicon, held_root: 99})

    def test_failure_categories_reconcile(self):
        train, held_out, _mixed = root_split_rows(fixture_rows())
        lexicon = build_lexicon(train)
        counts = diagnose(make_tokenizer(lexicon, "A5"), lexicon, held_out)
        n_compounds = sum(1 for r in held_out if r["cohort"] == "compound")
        self.assertEqual(sum(counts.values()), n_compounds)
        losses = threshold_losses(lexicon, held_out)
        self.assertEqual(losses, counts["threshold_loss"])
        summary = report(fixture_rows())
        receipt = Path(__file__).with_name("root_isolation_v1.json")
        self.assertEqual(summary, json.loads(receipt.read_bytes()))
        self.assertEqual(summary["root_overlap"], 0)
        self.assertEqual(summary["lexicon_root_overlap"], 0)
        self.assertGreater(summary["mixed"], 0)
        for group in ("validation", "test"):
            self.assertGreater(summary[group]["compounds"], 0)

    def test_isolation_checks_source_rows_and_surfaces(self):
        train, held, _ = root_split_rows(fixture_rows())
        for wrong in (dict(held[0], lexemes=train[0]["lexemes"]),
                      dict(held[0], surface=train[0]["surface"])):
            with self.assertRaises(IsolationError):
                assert_root_isolation(train, [wrong], build_lexicon(train))
        with self.assertRaises(IsolationError):
            root_split_rows([dict(train[0], lexemes=())])

    def test_distinct_failure_mechanisms(self):
        row = compound("bok", "hus")
        for reason, lex, settings in (
                ("exact", {"bok": 100, "hus": 100}, {}),
                ("absent_constituent", {"bok": 100}, {}),
                ("ranking_error", {"bok": 100, "hus": 100, "bokshus": 100000}, {}),
                ("threshold_loss", {"bok": 100, "hus": 100}, {"unknown_score": 100}),
                ("missing_candidate", {"bok": 100, "hus": 100}, {"allow_s": False})):
            with self.subTest(reason=reason):
                engine = make_tokenizer(lex, "A0", settings)
                results = diagnose(engine, lex, [row])
                self.assertEqual(results[reason], 1)
                self.assertEqual(sum(results.values()), 1)
                self.assertEqual(engine.unknown_score, settings.get("unknown_score", 0))


if __name__ == "__main__":
    unittest.main()
