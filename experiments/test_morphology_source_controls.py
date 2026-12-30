"""Fictional 128-row source-rendering and independent control mechanics."""
import json
from hashlib import sha256
from types import MappingProxyType
import unittest
from .morphology_partition import Partition
from .morphology_source_controls import published_stimuli, freeze_external_controls, evaluate_external_controls
from .morphology_eval import evaluate_distinct_pairs
from .morphology_development import TaskQuery, DerivationVeto
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer
from tokenizer_engine.compounds import CompoundTokenizer


def corpus():
    # The published count/heading parser is exercised without real stimuli.
    letters = "abcdefghijklmnopqrstuvwxyz"
    rows = []
    for condition, count in (("Pseudo-compound", 32), ("Orthographic control", 32), ("Compound", 64)):
        head = len(rows)
        rows.append(f"**{condition} condition**")
        for i in range(count):
            index = head + i
            tail = letters[index // 26] + letters[index % 26]
            rows.append(f"| fikt{tail} | loma | FIKT |")
    return "\n".join(f"{i}\t{row}" for i, row in enumerate(rows)).encode()


class ControlTests(unittest.TestCase):
    def test_exact_capture_and_counts(self):
        raw = corpus()
        source = published_stimuli(raw, expected_sha256=sha256(raw).hexdigest())
        self.assertEqual(source.report()["source_counts"], {"pseudo": 32, "orthographic": 32, "compound": 64})
        self.assertNotIn("fikt", repr(source))
        with self.assertRaises(ValueError):
            published_stimuli(raw+b"\n", expected_sha256=sha256(raw).hexdigest())
        broken = raw.replace(b"fiktab", b"fiktaa", 1)
        with self.assertRaises(ValueError):
            published_stimuli(broken, expected_sha256=sha256(broken).hexdigest())

    def test_publisher_strikeout_cannot_be_scored(self):
        raw = corpus().replace(b"| fiktaa | loma | FIKT |",
            b"<tr><td><s>fiktaa</s></td><td><s>loma</s></td><td><s>FIKT</s></td></tr>")
        source = published_stimuli(raw, expected_sha256=sha256(raw).hexdigest())
        self.assertEqual(source.report()["publisher_struck_rows"], 1)
        part = Partition(MappingProxyType({}), json.dumps({"partition_sha256": "a"*64}))
        cohort, strict = freeze_external_controls(source, part, exposure_words=("unseen",))
        self.assertEqual(cohort.report()["selected"], 127)
        self.assertEqual(strict.report()["dispositions"]["pseudo"]["publisher_struck"], 1)
        broken = raw.replace(b"<s>loma</s>", b"loma")
        with self.assertRaises(ValueError):
            published_stimuli(broken, expected_sha256=sha256(broken).hexdigest())

    def test_exclude_reserved_primary_and_exposed_before_inference(self):
        raw = corpus()
        source = published_stimuli(raw, expected_sha256=sha256(raw).hexdigest())
        # One literal prime reserved, one primary-development prime,
        # and a distinct prior-exposure prime; target is development.
        part = Partition(MappingProxyType({"fiktaa": "heldout", "fiktab": "development",
                                          "fikt": "development"}), json.dumps({"partition_sha256": "a"*64}))
        all_source, strict = freeze_external_controls(source, part, exposure_words=("fiktac",))
        self.assertEqual(all_source.report()["selected"], 125)
        self.assertEqual(strict.report()["strict_selected"], 0)
        self.assertEqual(all_source.report()["dispositions"]["pseudo"], {
            "known_exposure": 1, "primary_prime_overlap": 1,
            "reserved_family_overlap": 1, "selected_constituent_overlap": 29})
        self.assertFalse(all_source.report()["historical_independence_verified"])

    def test_real_control_metrics_with_fictional_words_and_zero_denominator(self):
        raw = corpus()
        source = published_stimuli(raw, expected_sha256=sha256(raw).hexdigest())
        part = Partition(MappingProxyType({}), json.dumps({"partition_sha256": "a"*64}))
        cohort, strict = freeze_external_controls(source, part, exposure_words=("unseen",))
        analyzer = MorphologyAnalyzer({"fikt": "noun", "aa": "noun", "fiktaa": "noun"})
        inf = TaskQuery(analyzer, "inflection")
        der = TaskQuery(analyzer, "derivation")
        base = CompoundTokenizer({"fikt": 10, "aa": 10})
        result = evaluate_external_controls(cohort, inflection_analyzer=inf, derivation_analyzer=der,
                                           baseline=base, candidate=DerivationVeto(base, der))
        self.assertEqual(result["distinct_lexeme_pairs"]["total"], 64)
        self.assertEqual(result["distinct_lexeme_pairs"]["resolved"], 2)
        self.assertEqual(result["distinct_lexeme_pairs"]["false_merges"], 1)
        self.assertEqual(result["pseudo"]["baseline_splits"], 1)
        self.assertEqual(result["compound"]["total"], 64)
        self.assertEqual(result["cohort_sha256"], strict.report()["active_cohort_sha256"])
        self.assertIsNone(evaluate_distinct_pairs((), analyzer=inf)["conditional_error"])
        with self.assertRaises(ValueError):
            evaluate_distinct_pairs((("fikt","fikt"),), analyzer=inf)
