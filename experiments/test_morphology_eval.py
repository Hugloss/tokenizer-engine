"""Authored controls for the separate C7 and C8 error denominators."""
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer

if __package__:
    from .morphology_eval import Case, evaluate
else:
    from morphology_eval import Case, evaluate


class MorphologyEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = MorphologyAnalyzer(
            {"hus": "noun", "snabb": "adjective", "bok": "noun",
             "lag": "noun", "laga": "verb"},
            # Deliberately wrong paradigm to exercise the false-merge guard.
            paradigms={"hus": {"bilar": (("number", "plural"),)}})
        self.baseline = CompoundTokenizer({"snabb": 100})
        self.candidate = CompoundTokenizer({"snabb": 100, "het": 100})
        self.house = Case("huset", "inflection", "hus", (("definiteness", "definite"),))
        self.derived = Case("snabbhet", "derivation", "snabb", (("derivational_suffix", "het"),))

    def score(self, rows, pairs=()):
        return evaluate(rows, pairs, analyzer=self.analyzer,
                        baseline=self.baseline, candidate=self.candidate)

    def test_denominators(self):
        report = self.score([
            self.house,
            Case("böcker", "inflection", "bok", (("number", "plural"),)),
            Case("lagar", "inflection", "laga", (("tense", "present"),)),
            Case("husen", "inflection", "hus", (("number", "plural"),))],
            [("hus", "bilar"), ("hus", "bok"), ("hus", "böcker"),
             ("snabbhet", "snabb"), ("hus", "lagar")])
        self.assertEqual(report["inflection"], dict(
            total=4, unknown=1, ambiguous=1, coverage=0.5, base_correct=2, exact_correct=1,
            base_accuracy=0.5, exact_accuracy=0.25))
        self.assertEqual(report["distinct_pairs"], dict(
            total=5, resolved=2, false_merges=1, coverage=0.4,
            error_rate=0.2, conditional_error=0.5))
        self.assertIsNone(report["derivation_splits"]["delta"])

    def test_correct_derivation_can_still_be_split(self):
        report = self.score([self.derived])
        self.assertEqual(report["derivation"]["exact_accuracy"], 1)
        self.assertIsNone(report["distinct_pairs"]["conditional_error"])
        self.assertIsNone(report["inflection"]["base_accuracy"])
        guard = report["derivation_splits"]
        self.assertEqual((guard["introduced"], guard["removed"], guard["delta"]), (1, 0, 1))
        self.baseline, self.candidate = self.candidate, self.baseline
        self.assertEqual(self.score([self.derived])["derivation_splits"]["delta"], -1)

    def test_partial_splits_count(self):
        self.candidate = CompoundTokenizer({"snabb": 100}, allow_unknown_span=True,
                                           unknown_span_penalty=0, unknown_span_per_char=0.05)
        guard = self.score([self.derived])["derivation_splits"]
        self.assertEqual(guard["candidate"], dict(count=1, rate=1, partial=1, partial_rate=1))

    def test_reject_repeated_evidence(self):
        for rows, pairs in [([], []), ([self.house], ["ab"]), ([self.house, self.house], []),
                            ([self.house], [("hus", "hus")]),
                            ([self.house], [("hus", "bok"), ("bok", "hus")])]:
            with self.assertRaises(ValueError):
                self.score(rows, pairs)

    def test_authored_guard_receipt(self):
        import json
        if __package__:
            from .morphology_receipt import authored_receipt
        else:
            from morphology_receipt import authored_receipt

        options = dict(analyzer=dict(lexicon={"hus": "noun", "snabb": "adjective"},
                                     paradigms={"hus": {"bilar": [["number", "plural"]]}}),
                       baseline=dict(frequencies={"snabb": 100}),
                       candidate=dict(frequencies={"snabb": 100, "het": 100}),
                       max_split_increase=0, commit="abcdef0", created_utc="2026-12-29T00:00:00Z")

        def run(rows=(self.house, self.derived), pairs=(("hus", "bilar"),), **overrides):
            return authored_receipt(rows, pairs, **(options | overrides))

        for change in (dict(analyzer=dict(lexicon={12: "noun"})),
                       dict(baseline=dict(frequencies={12: 100})),
                       dict(candidate=dict(frequencies={12: 100}))):
            with self.assertRaisesRegex(TypeError, "configuration keys"):
                run(**change)
        failed = run()
        self.assertEqual(json.loads(json.dumps(failed)), run())
        self.assertNotIn("snabb", json.dumps(failed))
        self.assertEqual(failed["status"], "negative_result")
        self.assertFalse(failed["promotion_eligible"])
        self.assertEqual(failed["guard_metrics"], dict(
            total=1, introduced=1, removed=0, delta=1, max_split_increase=0, passed=False))
        metrics = failed["arms"]["analyzer"]["metrics"]
        self.assertEqual(metrics["derivation"]["exact_accuracy"], 1)
        self.assertEqual(metrics["distinct_pairs"]["false_merges"], 1)
        self.assertNotEqual(run(pairs=())["data"], failed["data"])
        equal = run(candidate=options["baseline"])
        self.assertTrue(equal["guard_metrics"]["passed"])
        self.assertNotEqual(equal["arms"]["candidate"]["config_sha256"],
                            failed["arms"]["candidate"]["config_sha256"])
        absent = run(rows=[self.house])
        self.assertIsNone(absent["guard_metrics"]["passed"])
        self.assertEqual(absent["status"], "inconclusive")
        for invalid in (True, -1, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                run(max_split_increase=invalid)
