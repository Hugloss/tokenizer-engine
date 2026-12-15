"""WSD021 source-independence and deliberate original-receipt tamper rejection."""

import copy
import json
from pathlib import Path
import unittest

from audit import (
    HERE, OLD_OUTCOME_SHA, NEW_OUTCOME_SHA,
    audit, independent_frame_match, inspect, original_sources,
)
from tokenizer_engine.sense_router import ContextDocument


class WSD021SourceAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy0=json.loads((HERE/"legacy_WSD021_seed0.json").read_text(
            encoding="utf-8"))
        cls.changed0=json.loads((HERE/"receipt_WSD021_seed0.json").read_text(
            encoding="utf-8"))
        cls.legacy123=json.loads((HERE/"legacy_WSD021_seed123.json").read_text(
            encoding="utf-8"))
        cls.changed123=json.loads((HERE/"receipt_WSD021_seed123.json").read_text(
            encoding="utf-8"))
        cls.source=original_sources()

    def test_both_original_exact_git_source_receipts(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                got=audit(seed)
                self.assertEqual(got["source_case_count"],36)
                self.assertEqual(got["baseline_correct"],22)
                self.assertEqual(got["corrected_correct"],36)
                self.assertEqual(got["old_correct_preserved"],22)
                self.assertEqual(got["old_false_conflicts"],4)
                self.assertEqual(got["new_false_conflicts"],0)
                self.assertEqual(got["old_false_matches"],9)
                self.assertEqual(got["new_false_matches"],0)
                self.assertEqual(got["legacy_full_sha"],OLD_OUTCOME_SHA)
                self.assertEqual(got["candidate_full_sha"],NEW_OUTCOME_SHA)
        self.assertEqual(self.legacy0["outcomes"],self.legacy123["outcomes"])
        self.assertEqual(
            self.changed0["all_original_comparisons"],
            self.changed123["all_original_comparisons"],
        )

    def test_original_and_new_independent_interpreter_is_not_gold_aware(self):
        _,group=self.source
        doc=ContextDocument.from_text(
            "Eva bilade ner till Lund och Bo bilade upp köksgolvet."
        )
        m=doc.mentions("bilade")[0]
        before=independent_frame_match(
            doc,m,group["movement_window"],segment_bound=False,
        )
        after=independent_frame_match(
            doc,m,group["movement_window"],segment_bound=True,
        )
        self.assertEqual(before["matched_senses"],["demolish","drive"])
        self.assertEqual(before["reason"],"conflicting_senses")
        self.assertEqual(after["matched_senses"],["drive"])
        self.assertEqual(after["matched_frames"],["motion.drive"])

    def test_independent_ordered_gaps_cannot_skip_second_original_focus(self):
        _,groups=self.source
        doc=ContextDocument.from_text(
            "Eva bilade och Bo bilade ner till Lund."
        )
        first,second=doc.mentions("bilade")
        self.assertEqual(independent_frame_match(
            doc,first,groups["ordered_direction"],
            segment_bound=False,
        )["matched_senses"],["drive"])
        self.assertEqual(independent_frame_match(
            doc,first,groups["ordered_direction"],
            segment_bound=True,
        )["matched_senses"],[])
        self.assertEqual(independent_frame_match(
            doc,second,groups["ordered_direction"],
            segment_bound=True,
        )["matched_senses"],["drive"])

    def test_independent_second_focus_blocker_is_not_first_focus_blocker(self):
        _,groups=self.source
        doc=ContextDocument.from_text(
            "Hon kastade in handduken och Bo kastade in handduken inte."
        )
        first,second=doc.mentions("handduken")
        self.assertEqual(independent_frame_match(
            doc,first,groups["towel_blocker"],
            segment_bound=False,
        )["matched_senses"],[])
        self.assertEqual(independent_frame_match(
            doc,first,groups["towel_blocker"],
            segment_bound=True,
        )["matched_senses"],["give_up"])
        self.assertEqual(independent_frame_match(
            doc,second,groups["towel_blocker"],
            segment_bound=True,
        )["matched_senses"],[])

    def test_one_original_wrong_frame_prediction_is_rejected(self):
        forged=copy.deepcopy(self.legacy0)
        forged["outcomes"][0]["matched_senses"]=["drive"]
        with self.assertRaisesRegex(ValueError,"raw case SHA"):
            inspect(forged,self.changed0,source=self.source)

    def test_one_corrected_prediction_corruption_is_rejected(self):
        forged=copy.deepcopy(self.changed0)
        forged["all_original_comparisons"][0]["new"]["reason"]="unknown"
        with self.assertRaisesRegex(ValueError,"raw case SHA"):
            inspect(self.legacy0,forged,source=self.source)

    def test_changed_original_case_or_reviewed_gold_rejected(self):
        forged=copy.deepcopy(self.changed0)
        forged["all_original_comparisons"][3]["expected_senses"]=[]
        with self.assertRaises(ValueError):
            inspect(self.legacy0,forged,source=self.source)

    def test_deleted_original_row_or_denominator_rejected(self):
        forged=copy.deepcopy(self.changed0)
        forged["all_original_comparisons"].pop()
        with self.assertRaises(ValueError):
            inspect(self.legacy0,forged,source=self.source)

    def test_forged_source_implementation_identity_rejected(self):
        forged=copy.deepcopy(self.changed0)
        forged["source_sha256"]["src/tokenizer_engine/contextual_frames.py"]="0"*64
        with self.assertRaises(ValueError):
            inspect(self.legacy0,forged,source=self.source)

    def test_source_word_codepoint_or_byte_position_rejected(self):
        forged=copy.deepcopy(self.changed0)
        forged["all_original_comparisons"][0]["new"]["byte_start"]+=1
        with self.assertRaises(ValueError):
            inspect(self.legacy0,forged,source=self.source)

    def test_forged_candidate_comparison_summary_rejected(self):
        forged=copy.deepcopy(self.changed0)
        forged["corrected_correct"]=35
        with self.assertRaisesRegex(ValueError,"scorecard"):
            inspect(self.legacy0,forged,source=self.source)

    def test_research_scope_stays_synthetic_and_private_safe(self):
        rows,rules=self.source
        self.assertEqual(len(rows),36)
        self.assertEqual(rules["movement_window"][0]["provenance"],
                         "first_party_authored_source_only_WSD021")
        for case in rows:
            self.assertEqual(set(case),{
                "id","rule_group","group","source","focus",
                "occurrence","expected_senses","annotation",
            })
            self.assertFalse(any(key in case for key in (
                "private","publisher_zip","private_question",
                "train_split","model_predictions","gold_prob",
            )))


if __name__=="__main__":
    unittest.main()
