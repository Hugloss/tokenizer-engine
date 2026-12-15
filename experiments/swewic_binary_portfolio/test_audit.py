"""Independent WSD018 full-source and forged-outcome rejection checks.

No publisher text is opened or published: only WSD014's existing
redacted 1,500 label/Boolean-decision original evidence is inspected.
"""

import copy
import unittest

from audit import (
    ORIGINAL_OUTCOME_SHA, RUN, MEASURED_HEAD, audit,
    inspect, inspect_canonical_wrapper, original_wsd014, read_receipt,
)


class WSD018IndependentAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m0,cls.p0=read_receipt("0")
        cls.m123,cls.p123=read_receipt("123")
        cls.original=original_wsd014()

    def inspect_modified(self, change, *, mutate_manifest=False):
        manifest=copy.deepcopy(self.m0)
        payload=copy.deepcopy(self.p0)
        change(payload)
        if mutate_manifest:
            for field in payload:
                if field!="complete_predictions":
                    manifest[field]=payload[field]
        return inspect("0",manifest,payload,original_source=self.original)

    def test_both_original_exact_git_source_receipts_replay(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                result=audit(seed)
                self.assertEqual(result["measured_head"],MEASURED_HEAD)
                self.assertEqual(result["source_case_n"],1500)
                self.assertEqual(result["test_clean_n"],999)
                self.assertEqual(result["default_policy"],"char_reference")
                self.assertFalse(result["development_gate_passed"])
                self.assertEqual(result["original_char_correct"],569)
                self.assertEqual(result["union_correct"],567)
                self.assertEqual(result["original_char_same_tp"],109)
                self.assertEqual(result["union_same_tp"],130)
                self.assertEqual(result["original_char_false_positive"],39)
                self.assertEqual(result["union_false_positive"],62)
                self.assertEqual(result["unanimous_selected"],906)
                self.assertEqual(result["full_outcomes_sha256"],ORIGINAL_OUTCOME_SHA)
        left={key:value for key,value in self.p0.items() if key!="hash_seed"}
        right={key:value for key,value in self.p123.items() if key!="hash_seed"}
        self.assertEqual(left,right)

    def test_original_negative_recall_and_false_positive_tradeoff_retained(self):
        a=self.p0["all_metrics"]["test_clean"]["char_reference"]
        b=self.p0["all_metrics"]["test_clean"]["positive_union"]
        c=self.p0["all_metrics"]["test_clean"]["unanimous"]
        self.assertEqual((a["tp"],a["fn"],a["tn"],a["fp"]),
                         (109,391,460,39))
        self.assertEqual((b["tp"],b["fn"],b["tn"],b["fp"]),
                         (130,370,437,62))
        self.assertEqual((c["correct"],c["selected"],c["abstained"]),
                         (509,906,93))
        self.assertLess(c["selected_accuracy"],a["selected_accuracy"])
        self.assertFalse(self.p0["model_promoted"])

    def test_single_prediction_tampering_is_rejected(self):
        def mutate(x):
            row=x["complete_predictions"]["test"][729]
            row["predictions"][6]=True
        with self.assertRaises(ValueError):
            self.inspect_modified(mutate)

    def test_case_gold_forgery_not_accepted(self):
        def mutate(x):
            row=x["complete_predictions"]["test"][300]
            row["gold_same"]=not row["gold_same"]
        with self.assertRaises(ValueError):
            self.inspect_modified(mutate)

    def test_case_order_or_identity_forgery_rejected(self):
        def mutate(x):
            rows=x["complete_predictions"]["dev"]
            rows[15],rows[16]=rows[16],rows[15]
        with self.assertRaises(ValueError):
            self.inspect_modified(mutate)

    def test_missing_original_dev_or_test_cases_rejected(self):
        for split in ("dev","test"):
            def mutate(x):
                x["complete_predictions"][split].pop()
            with self.subTest(split=split),self.assertRaises(ValueError):
                self.inspect_modified(mutate)

    def test_competing_model_votes_forged_under_original_case_rejected(self):
        def mutate(x):
            row=x["complete_predictions"]["test"][8]
            row["votes"][0]=not row["votes"][0]
        with self.assertRaises(ValueError):
            self.inspect_modified(mutate)

    def test_overclaimed_accuracy_or_precision_summary_rejected(self):
        def mutate(x):
            x["all_metrics"]["test_clean"]["positive_union"]["correct"]=999
        with self.assertRaisesRegex(ValueError,"class-sliced/coverage scores"):
            self.inspect_modified(mutate,mutate_manifest=True)

    def test_false_dev_challenger_or_threshold_changes_rejected(self):
        def mutate(x):
            x["developer_only_selection"]["selected"]="positive_union"
            x["developer_only_selection"]["dev_gate_passed"]=True
        with self.assertRaisesRegex(ValueError,"candidate selected"):
            self.inspect_modified(mutate,mutate_manifest=True)

    def test_modified_historical_source_sha_rejected(self):
        def mutate(x):
            x["source_sha256"]["src/tokenizer_engine/binary_vote_portfolio.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"Git code/blob digest"):
            self.inspect_modified(mutate,mutate_manifest=True)

    def test_wrong_reported_wsd014_model_identity_rejected(self):
        def mutate(x):
            x["verified_original_WSD014_run"]=RUN
        with self.assertRaisesRegex(ValueError,"source, scorer or model-promotion identity"):
            self.inspect_modified(mutate,mutate_manifest=True)

    def test_source_has_only_redacted_ids_booleans_and_no_publisher_text(self):
        for split in ("dev","test"):
            rows=self.p0["complete_predictions"][split]
            self.assertTrue(rows)
            for x in rows:
                self.assertEqual(set(x),{
                    "case_id","gold_same","votes","vote_source_sha256",
                    "predictions","abstention_reasons",
                })
                self.assertNotIn("sentence",x)
                self.assertNotIn("focus",x)
                self.assertNotIn("text",x)
                self.assertNotIn("lemma",x)
                self.assertTrue(x["case_id"].startswith(split+":"))

    def test_mismatched_independent_manifest_fail_closed(self):
        manifest=copy.deepcopy(self.m0)
        manifest["all_metrics"]["test_clean"]["char_reference"]["correct"]=1000
        with self.assertRaisesRegex(ValueError,"numeric manifest diverges"):
            inspect("0",manifest,self.p0,original_source=self.original)

    def test_forged_source_gold_trace_rejected(self):
        changed=copy.deepcopy(self.original)
        changed["complete_test_trace"][101]["gold_same"]=not changed[
            "complete_test_trace"][101]["gold_same"]
        with self.assertRaisesRegex(ValueError,"original immutable WSD014 source trace"):
            inspect("0",self.m0,self.p0,original_source=changed)

    def test_canonical_unique_study_receipts_are_source_identical(self):
        from pathlib import Path
        import json
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                path=Path(__file__).with_name(f"receipt_WSD018_seed{seed}.json")
                wrapper=json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(wrapper["study"],"WSD018")
                self.assertEqual(
                    wrapper["historical_original_study_id"],
                    "WSD015_binary_decision_portfolios",
                )
                inspect_canonical_wrapper(wrapper,seed)

    def test_forged_canonical_study_number_or_source_blob_rejected(self):
        from pathlib import Path
        import json
        base=json.loads((Path(__file__).with_name(
            "receipt_WSD018_seed0.json")).read_text(encoding="utf-8"))
        for key,value in (
            ("study","WSD015"),
            ("original_numeric_manifest_git_blob","0"*40),
            ("original_lossless_case_archive_git_blob","0"*40),
            ("original_clean_char_correct",999),
            ("original_hash_seed","123"),
            ("original_development_selected","positive_union"),
        ):
            with self.subTest(key=key):
                bad=copy.deepcopy(base)
                bad[key]=value
                with self.assertRaises(ValueError):
                    inspect_canonical_wrapper(bad,"0")

    def test_mismatched_seed_rejected(self):
        with self.assertRaises(ValueError):
            inspect("123",self.m0,self.p0,original_source=self.original)


if __name__=="__main__":
    unittest.main()
