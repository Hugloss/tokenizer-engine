"""WSD012: frozen earlier-public stress check without semantic gold leakage."""

import copy
import inspect
import unittest

from benchmarks.context_challenges.benchmark import score
from experiments.wsd010_public_transfer import benchmark as study
from tokenizer_engine.contextual_cues import CueRule, compile_cue_rules


class PriorPublicTransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.rules=study.read_original()

    def test_exact_frozen_source_and_denominator(self):
        self.assertEqual(len(self.cases),56)
        supported=[c for c in self.cases
                   if self.rules.for_surface(c["focus"])]
        self.assertEqual(len(supported),14)
        self.assertEqual(len(self.cases)-len(supported),42)
        self.assertEqual(
            {c["focus"] for c in supported},
            {"bilade","fil","nyckeln","handduken"},
        )

    def test_predictor_has_no_gold_or_group_arguments(self):
        names=set(inspect.signature(study.predict_one).parameters)
        self.assertEqual(names,{"identifier","text","focus","occurrence","rules"})
        for forbidden in ("gold_sense","rationale","phenomenon","group"):
            self.assertNotIn(forbidden,names)

    def test_repeated_same_sentence_mentions_have_distinct_exact_coordinates(self):
        group=[c for c in self.cases if c["id"] in ("sv-bila-03","sv-bila-04")]
        self.assertEqual(len(group),2)
        a,b=[study.predict_one(identifier=c["id"],text=c["text"],
                               focus=c["focus"],occurrence=c["occurrence"],
                               rules=self.rules) for c in group]
        self.assertEqual(a["source_sha256"],b["source_sha256"])
        self.assertNotEqual(a["start"],b["start"])
        self.assertNotEqual(a["byte_start"],b["byte_start"])

    def test_no_unknown_cue_rule_can_cover_other_focus(self):
        for c in self.cases:
            if self.rules.for_surface(c["focus"]):
                continue
            row=study.predict_one(identifier=c["id"],text=c["text"],
                                  focus=c["focus"],occurrence=c["occurrence"],
                                  rules=self.rules)
            self.assertIsNone(row["predicted_sense"])
            self.assertFalse(row["supported"])
            self.assertEqual(row["reason"],"unsupported_focus")
            self.assertEqual(row["matched_cue_families"],())

    def test_gold_mutation_cannot_change_predictions(self):
        case=next(c for c in self.cases if c["focus"]=="bilade")
        before=study.predict_one(identifier=case["id"],text=case["text"],
                                 focus=case["focus"],occurrence=case["occurrence"],
                                 rules=self.rules)
        changed=copy.deepcopy(case)
        changed["gold_sense"]="fabricated_gold"
        changed["rationale"]="fake rationale"
        changed["group"]="leaked group"
        changed["phenomenon"]="semantic leak"
        after=study.predict_one(identifier=changed["id"],text=changed["text"],
                                focus=changed["focus"],occurrence=changed["occurrence"],
                                rules=self.rules)
        self.assertEqual(before,after)

    def test_rule_source_is_not_updated_by_evaluation(self):
        original=self.rules.source_sha256
        c=self.cases[0]
        _=study.predict_one(identifier=c["id"],text=c["text"],focus=c["focus"],
                            occurrence=c["occurrence"],rules=self.rules)
        self.assertEqual(self.rules.source_sha256,original)
        self.assertEqual(len(self.rules.rules),29)

    def test_full_report_is_accounted_and_hash_seed_controlled(self):
        import os
        from unittest.mock import patch
        with patch.dict(os.environ,{"PYTHONHASHSEED":"0"}):
            result=study.run()
        self.assertEqual(result["all_cases"],56)
        self.assertEqual(result["supported_cases"],14)
        self.assertEqual(result["unsupported_cases"],42)
        self.assertEqual(len(result["all_original_predictions"]),56)
        self.assertEqual(result["source_main_before_experiment"],
                         "0d3d5d1ca82889bdb7565187cb80e87f3dd347c0")
        self.assertEqual(result["full_prediction_sha256"],
                         study.sha(result["all_original_predictions"]))
        self.assertEqual(result["scores"]["abstain_all"]["n"],56)
        self.assertEqual(result["scores"]["unchanged_wsd010"]["n"],56)
        self.assertEqual(result["scores"]["supported_only"]["n"],14)
        self.assertEqual(result["scores"]["unsupported_only"]["n"],42)

    def test_invalid_span_or_scalar_input_fails_without_gold(self):
        c=next(c for c in self.cases if c["focus"]=="fil")
        params=dict(identifier=c["id"],text=c["text"],focus=c["focus"],
                    occurrence=c["occurrence"],rules=self.rules)
        with self.assertRaises((ValueError,TypeError)):
            study.predict_one(**{**params,"occurrence":999})
        with self.assertRaises((ValueError,TypeError)):
            study.predict_one(**{**params,"occurrence":True})
        with self.assertRaises((ValueError,TypeError)):
            study.predict_one(**{**params,"text":"\ud800"})
        with self.assertRaises((ValueError,TypeError)):
            study.predict_one(**{**params,"identifier":""})


if __name__=="__main__":
    unittest.main()
