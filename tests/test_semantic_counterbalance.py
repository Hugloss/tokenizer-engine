"""SEM002 — exact A/B-counterbalanced public semantic-choice controls.

Tests verify paired *meaning* consistency, not a trained model's accuracy.
No private text, network inference, gold-driven model prompts or corpus edits.
"""
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmarks.semantic_choices import benchmark as sem001
from benchmarks.semantic_counterbalance import benchmark as paired
from tokenizer_engine.sense_fusion import find_mentions
from tokenizer_engine.utf8 import encode_utf8


class CounterbalancedSemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = paired.load_public_cases()
        cls.ids = frozenset(case["id"] for case in cls.cases)

    def test_exact_frozen_public_original_and_denominators(self):
        raw = sem001.CASES.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         paired.PUBLIC_CASES_SHA256)
        self.assertEqual(len(self.cases), 36)
        self.assertEqual(len(self.ids), 36)
        self.assertEqual(set(x["phenomenon"] for x in self.cases),
                         sem001.PHENOMENA)
        for label in sem001.PHENOMENA:
            examples = [x for x in self.cases if x["phenomenon"] == label]
            self.assertEqual(len(examples), 12)
            self.assertEqual(sum(x["gold_choice"] == "a" for x in examples), 5)
            self.assertEqual(sum(x["gold_choice"] == "b" for x in examples), 5)
            self.assertEqual(sum(x["gold_choice"] is None for x in examples), 2)

    def test_model_inputs_expose_no_gold_or_group_and_swap_only_options(self):
        old = paired.model_inputs(self.cases, order="original")
        flipped = paired.model_inputs(self.cases, order="swapped")
        self.assertEqual(len(old), len(flipped))
        self.assertEqual({row["id"] for row in old}, self.ids)
        for expected, a, b in zip(self.cases, old, flipped, strict=True):
            with self.subTest(id=expected["id"]):
                self.assertEqual(set(a), paired.MODEL_INPUT_FIELDS)
                self.assertEqual(set(b), paired.MODEL_INPUT_FIELDS)
                self.assertEqual(a["id"], b["id"])
                for key in ("text", "focus", "occurrence"):
                    self.assertEqual(a[key], b[key])
                    self.assertEqual(a[key], expected[key])
                self.assertEqual(a["candidate_a"], expected["candidate_a"])
                self.assertEqual(a["candidate_b"], expected["candidate_b"])
                self.assertEqual(b["candidate_a"], expected["candidate_b"])
                self.assertEqual(b["candidate_b"], expected["candidate_a"])
                for forbidden in (
                    "gold_choice", "rationale", "group", "phenomenon",
                    "language", "model_result", "private_source_id",
                ):
                    self.assertNotIn(forbidden, a)
                    self.assertNotIn(forbidden, b)
                self.assertNotEqual(a["candidate_a"].casefold(),
                                    a["candidate_b"].casefold())

    def test_unicode_focus_ordinal_and_byte_positions_are_untouched(self):
        original = paired.model_inputs(self.cases, order="original")
        swapped = paired.model_inputs(self.cases, order="swapped")
        for a,b in zip(original,swapped,strict=True):
            old = find_mentions(a["text"], a["focus"])[a["occurrence"]]
            new = find_mentions(b["text"], b["focus"])[b["occurrence"]]
            self.assertEqual(old, new)
            encoded = encode_utf8(a["text"])
            self.assertEqual(encoded.ids, encode_utf8(b["text"]).ids)
            self.assertEqual(
                encoded.codepoint_byte_offsets[old.start],
                len(a["text"][:old.start].encode("utf-8")),
            )
            self.assertEqual(
                encoded.codepoint_byte_offsets[old.end],
                len(a["text"][:old.end].encode("utf-8")),
            )
        self.assertTrue(any("å" in c["text"].lower() for c in self.cases))
        self.assertEqual(
            len({(c["text"],c["focus"],c["occurrence"])
                 for c in self.cases}), len(self.cases)
        )

    def test_gold_copy_is_only_an_integrity_control(self):
        gold = {c["id"]:c["gold_choice"] for c in self.cases}
        report = paired.score_paired(self.cases, gold,
                                     {k:paired.swap_choice(v) for k,v in gold.items()})
        self.assertEqual(report["paired"]["both_correct"], 36)
        self.assertEqual(report["paired"]["same_semantic_meaning"], 36)
        self.assertEqual(report["paired"]["answerable_both_correct"], 30)
        self.assertEqual(report["paired"]["answerable_both_selected"], 30)
        self.assertEqual(report["paired"]["underspecified_both_abstained"], 6)
        self.assertEqual(report["paired"]["confident_wrong_answerable_any_order"], 0)
        self.assertEqual(report["original_accuracy"], 1.)
        self.assertEqual(report["swapped_semantic_accuracy"], 1.)
        self.assertEqual(report["macro_paired_correct_accuracy"], 1.)
        self.assertEqual(report["contrast_groups"],
                         report["contrast_groups_both_orders_exact"])
        self.assertEqual(report["status"], "paired_public_score")

    def test_balanced_gold_does_not_detect_always_a_position_bias(self):
        constant = {c["id"]:"a" for c in self.cases}
        report = paired.score_paired(self.cases, constant, constant)
        self.assertEqual(report["original_accuracy"], 15/36)
        self.assertEqual(report["swapped_semantic_accuracy"], 15/36)
        self.assertEqual(report["paired"]["same_semantic_meaning"], 0)
        self.assertEqual(report["paired"]["both_correct"], 0)
        self.assertEqual(report["paired"]["same_raw_option_position_selected"], 36)
        self.assertEqual(report["paired"]["contradictory_selected_meanings"], 36)
        self.assertEqual(report["paired"]["both_selected"], 36)
        self.assertEqual(report["paired"]["unsafe_underspecified_any_selection"], 6)
        self.assertEqual(report["paired"]["underspecified_both_abstained"], 0)
        for summary in report["per_phenomenon"].values():
            self.assertEqual(summary["n"], 12)
            self.assertEqual(summary["same_semantic_meaning"], 0)
            self.assertEqual(summary["both_correct"], 0)

    def test_constant_b_has_identical_position_failure(self):
        constant = {c["id"]:"b" for c in self.cases}
        report = paired.score_paired(self.cases, constant, constant)
        self.assertEqual(report["original_accuracy"], 15/36)
        self.assertEqual(report["swapped_semantic_accuracy"], 15/36)
        self.assertEqual(report["paired"]["both_correct"], 0)
        self.assertEqual(report["paired"]["same_semantic_meaning"], 0)
        self.assertEqual(report["paired"]["same_raw_option_position_selected"], 36)

    def test_abstain_all_is_perfectly_consistent_but_not_accurate(self):
        abstain = {c["id"]:None for c in self.cases}
        report = paired.score_paired(self.cases, abstain, abstain)
        self.assertEqual(report["paired"]["same_semantic_meaning"], 36)
        self.assertEqual(report["paired"]["both_correct"], 6)
        self.assertEqual(report["paired"]["answerable_n"], 30)
        self.assertEqual(report["paired"]["answerable_both_coverage"], 0)
        self.assertEqual(report["paired"]["both_abstained"], 36)
        self.assertEqual(report["paired"]["underspecified_both_abstained"], 6)
        self.assertEqual(report["original_answerable_coverage"], 0)
        self.assertEqual(report["swapped_answerable_coverage"], 0)

    def test_consistent_wrong_meaning_still_does_not_pass(self):
        original = {c["id"]:"a" for c in self.cases}
        flipped = {c["id"]:"b" for c in self.cases}
        report = paired.score_paired(self.cases,original,flipped)
        self.assertEqual(report["paired"]["same_semantic_meaning"], 36)
        self.assertEqual(report["paired"]["both_correct"], 15)
        self.assertEqual(report["paired"]["same_raw_option_position_selected"], 0)
        self.assertEqual(report["paired"]["unsafe_underspecified_any_selection"], 6)
        self.assertEqual(report["contrast_groups_both_orders_exact"], 0)

    def test_one_sided_abstention_and_wrong_answer_are_separate(self):
        original = {c["id"]:c["gold_choice"] for c in self.cases}
        swapped = {k:paired.swap_choice(v) for k,v in original.items()}
        answerable = next(c for c in self.cases if c["gold_choice"] == "a")
        ambiguous = next(c for c in self.cases if c["gold_choice"] is None)
        swapped[answerable["id"]] = None
        original[ambiguous["id"]] = "b"
        score = paired.score_paired(self.cases,original,swapped)
        self.assertEqual(score["paired"]["one_sided_abstention"], 2)
        self.assertEqual(score["paired"]["both_correct"], 34)
        self.assertEqual(score["paired"]["same_semantic_meaning"], 34)
        self.assertEqual(score["paired"]["unsafe_underspecified_any_selection"], 1)
        self.assertEqual(score["paired"]["confident_wrong_answerable_any_order"], 0)
        self.assertEqual(score["paired"]["answerable_both_selected"], 29)
        self.assertEqual(score["paired"]["underspecified_both_abstained"], 5)

    def test_complete_predictions_missing_extra_or_invalid_fail_closed(self):
        valid = {c["id"]:"a" for c in self.cases}
        corrupt = [
            {k:v for k,v in valid.items() if k != self.cases[0]["id"]},
            dict(valid, unknown="a"),
            dict(valid, **{self.cases[0]["id"]:True}),
            dict(valid, **{self.cases[0]["id"]:0}),
            dict(valid, **{self.cases[0]["id"]:"c"}),
        ]
        for item in corrupt:
            with self.subTest(reason=repr(item)[:60]),self.assertRaises(ValueError):
                paired.score_paired(self.cases,item,valid)
            with self.assertRaises(ValueError):
                paired.score_paired(self.cases,valid,item)
        with self.assertRaises(ValueError):
            paired.swap_choice("unknown")
        with self.assertRaises(ValueError):
            paired.swap_choice(False)

    def test_both_prediction_files_strict_jsonl_and_complete(self):
        choices = [
            json.dumps({"id":c["id"],"predicted_choice":"a"})
            for c in reversed(self.cases)
        ]
        original = sem001.load_predictions(io.StringIO("\n".join(choices)+"\n"),
                                           self.ids)
        self.assertEqual(len(original),36)
        for bad in (
            "\n".join(choices[:-1])+"\n",
            "\n".join(choices+[choices[0]])+"\n",
            choices[0].replace('"a"','"invalid"')+"\n",
            json.dumps({"id":"not-in-original","predicted_choice":"a"})+"\n",
            json.dumps({"id":self.cases[0]["id"],"predicted_choice":"a",
                        "gold_choice":"a"})+"\n",
        ):
            with self.subTest(serialized=bad[:100]),self.assertRaises(ValueError):
                sem001.load_predictions(io.StringIO(bad),self.ids)

    def test_cli_exports_two_exact_public_prompt_sets_without_labels(self):
        sets={}
        for order in ("original","swapped"):
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                status=paired.run(["inputs","--order",order])
            self.assertEqual(status,0,err.getvalue())
            self.assertEqual(err.getvalue(),"")
            sets[order]=[json.loads(line) for line in out.getvalue().splitlines()]
            self.assertEqual(len(sets[order]),36)
            self.assertEqual({r["id"] for r in sets[order]},self.ids)
            self.assertTrue(all(set(r)==paired.MODEL_INPUT_FIELDS
                                for r in sets[order]))
            self.assertNotIn("gold_choice",out.getvalue())
            self.assertNotIn("rationale",out.getvalue())
        for a,b in zip(sets["original"],sets["swapped"],strict=True):
            self.assertEqual(a["text"],b["text"])
            self.assertEqual(a["candidate_a"],b["candidate_b"])

    def test_cli_scoring_uses_two_complete_external_prediction_files(self):
        with tempfile.TemporaryDirectory() as work:
            original = Path(work)/"original.jsonl"
            swapped = Path(work)/"swapped.jsonl"
            for path,label in ((original,"a"),(swapped,"a")):
                path.write_text("".join(
                    json.dumps({"id":c["id"],"predicted_choice":label})+"\n"
                    for c in self.cases),encoding="utf-8")
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                status=paired.run([
                    "score","--original-predictions",str(original),
                    "--swapped-predictions",str(swapped),
                ])
            self.assertEqual(status,0,err.getvalue())
            report=json.loads(out.getvalue())
            self.assertEqual(report["paired"]["both_correct"],0)
            self.assertEqual(report["original_accuracy"],15/36)
            self.assertNotIn("candidate_a",out.getvalue())
            self.assertNotIn("candidate_b",out.getvalue())
            self.assertNotIn(self.cases[0]["text"],out.getvalue())
            swapped.write_text('{"id":"only-one","predicted_choice":"a"}\n',
                               encoding="utf-8")
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                status=paired.run([
                    "score","--original-predictions",str(original),
                    "--swapped-predictions",str(swapped),
                ])
            self.assertEqual(status,2)
            self.assertEqual(out.getvalue(),"")
            self.assertEqual(err.getvalue(),"SEM002 input rejected\n")
            self.assertNotIn(str(swapped),err.getvalue())

    def test_cli_rejects_private_cases_without_echoing_paths(self):
        for command in (
            ["inputs","--order","original","--cases","/secret/HEMLIG.jsonl"],
            ["score","--private","--cases","/secret/HEMLIG.jsonl"],
            ["score","--original-predictions","/secret/HEMLIG.jsonl"],
            ["inputs","--order","forged"],
        ):
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                with self.assertRaises(SystemExit) as result:
                    paired.run(command)
            self.assertEqual(result.exception.code,2)
            self.assertEqual(out.getvalue(),"")
            self.assertEqual(err.getvalue(),"SEM002 invalid command\n")
            self.assertNotIn("HEMLIG",err.getvalue())

    def test_public_gold_source_sha_prevents_case_replacement(self):
        source=sem001.CASES.read_bytes()
        self.assertEqual(sha256(source).hexdigest(),
                         paired.PUBLIC_CASES_SHA256)
        changed=[dict(c) for c in self.cases]
        changed[0]["text"]+=" En senare mening."
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"changed-but-balanced.jsonl"
            path.write_text("".join(
                json.dumps(x,ensure_ascii=False)+"\n" for x in changed),
                encoding="utf-8")
            with patch.object(sem001,"CASES",path):
                with self.assertRaisesRegex(ValueError,"original public SEM001"):
                    paired.load_public_cases()
                with self.assertRaises(ValueError):
                    paired.model_inputs(self.cases,order="original")

    def test_fake_gold_and_reordered_public_cases_rejected(self):
        forged=[dict(c) for c in self.cases]
        forged[0]["gold_choice"]="b"
        orig={c["id"]:"a" for c in self.cases}
        with self.assertRaises(ValueError):
            paired.score_paired(tuple(forged),orig,orig)
        with self.assertRaises(ValueError):
            paired.score_paired(tuple(reversed(self.cases)),orig,orig)
        with self.assertRaises(ValueError):
            paired.model_inputs(tuple(forged),order="swapped")

    def test_baseline_scorecard_determinism_and_no_predictions_claim(self):
        baseline=paired.baseline_controls(self.cases)
        self.assertEqual(set(baseline),{
            "scorer_oracle_not_a_model","always_a_both","always_b_both",
            "abstain_all_both","same_meaning_a_both",
        })
        self.assertEqual(baseline["scorer_oracle_not_a_model"]["paired"][
            "both_correct"],36)
        self.assertEqual(baseline["always_a_both"]["paired"][
            "same_semantic_meaning"],0)
        self.assertEqual(baseline["abstain_all_both"]["paired"][
            "both_correct"],6)
        self.assertEqual(baseline["same_meaning_a_both"]["paired"][
            "both_correct"],15)
        serialized=paired._canonical_bytes(baseline)
        self.assertEqual(serialized,paired._canonical_bytes(
            paired.baseline_controls(self.cases)))
        self.assertNotIn(b"SOURCE_PRIVATE",serialized)

    def test_external_prediction_dict_order_has_no_effect(self):
        left={c["id"]:"a" for c in self.cases}
        right={c["id"]:"b" for c in self.cases}
        report=paired.score_paired(self.cases,left,right)
        reordered=paired.score_paired(
            self.cases,dict(reversed(list(left.items()))),
            dict(reversed(list(right.items()))))
        self.assertEqual(report,reordered)
        self.assertEqual(report["paired"]["same_semantic_meaning"],36)
        self.assertEqual(report["paired"]["both_correct"],15)


if __name__=="__main__":
    unittest.main()
