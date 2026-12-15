"""WSD013 exact source-boundary and opt-in same-token overlap safety controls."""

from dataclasses import FrozenInstanceError, replace
import os
import pickle
import unittest
from unittest.mock import patch

from tokenizer_engine.contextual_cues import (
    CueRule, CueSpanAudit, RoutedNonoverlappingCueDecision,
    audit_cue_span_overlap, collect_cue_evidence, compile_cue_rules,
    route_cue_evidence, route_nonoverlapping_cue_evidence,
)
from tokenizer_engine.sense_fusion import SenseCandidate, TextSpan
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence,
)
from experiments.source_disjoint_cues.baseline_013 import read_source
from experiments.source_disjoint_cues.benchmark_013 import run as study_run


def candidates(rules):
    return tuple(
        SenseCandidate(sense_id,"reviewed "+sense_id)
        for sense_id in sorted({rule.sense_id for rule in rules.rules})
    )


def observed(text, rules, occurrence=0):
    document=ContextDocument.from_text(text)
    m=document.mentions("bilade")[occurrence]
    choices=candidates(rules)
    base=route_cue_evidence(document,m,choices,rules)
    strict=route_nonoverlapping_cue_evidence(document,m,choices,rules)
    return document,m,base,strict


class DisjointCueSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.groups=read_source()

    def test_all_new_original_38_counterfactual_cases_qualify(self):
        with patch.dict(os.environ,{"PYTHONHASHSEED":"0"}):
            result=study_run()
        self.assertEqual(result["n"],38)
        self.assertEqual(result["positive_count"],12)
        self.assertEqual(result["original_positive_preserved"],12)
        self.assertEqual(result["corrected_boundary_correct"],38)
        self.assertEqual(result["strict_correct"],38)
        self.assertEqual(result["legacy_correct_boundary"],21)
        self.assertEqual(result["legacy_correct_strict"],17)
        self.assertEqual(len(result["all_original_comparisons"]),38)
        self.assertTrue(result["preregistered_safety_gate_passed"])
        self.assertEqual(result["boundary_errors"],())
        self.assertEqual(result["strict_errors"],())

    def test_every_vertical_and_nonwhitespace_separator_blocks_cues(self):
        for case in self.cases:
            if case["group"] not in ("vertical","punctuation"):
                continue
            with self.subTest(case=case["id"]):
                document,m,base,strict=observed(
                    case["text"],self.groups["base"],case["occurrence"]
                )
                self.assertIsNone(base.chosen_sense)
                self.assertIsNone(strict.chosen_sense)
                self.assertEqual(base.observations,strict.audit.observations)
                self.assertFalse(strict.audit.suppressed)
                # Audited positions always refer to the unchanged source.
                self.assertEqual(document.text[m.start:m.end],m.surface)

    def test_horizontal_tab_nbsp_and_plain_spaces_remain_eligible(self):
        for case in self.cases:
            if case["group"]!="positive":
                continue
            with self.subTest(case=case["id"]):
                document,m,base,strict=observed(
                    case["text"],self.groups["base"],case["occurrence"]
                )
                self.assertEqual(base.chosen_sense,case["boundary_expected"])
                self.assertEqual(strict.chosen_sense,case["disjoint_expected"])
                self.assertEqual(len(strict.audit.accepted),2)
                self.assertEqual(strict.audit.suppressed,())
                self.assertEqual(strict.audit.conflicting,())
                for obs in strict.audit.accepted:
                    self.assertEqual(
                        document.byte_offsets[obs.cue_span.start],obs.byte_start
                    )
                    self.assertEqual(
                        document.byte_offsets[obs.cue_span.end],obs.byte_end
                    )

    def test_duplicate_family_aliases_of_same_token_no_longer_count_twice(self):
        for case in self.cases:
            if case["group"]!="alias" or case["id"]=="013-033":
                continue
            with self.subTest(case=case["id"]):
                _,_,base,strict=observed(case["text"],self.groups["alias"])
                self.assertEqual(base.chosen_sense,"drive")
                self.assertIsNone(strict.chosen_sense)
                self.assertEqual(len(strict.audit.observations),2)
                self.assertEqual(len(strict.audit.accepted),1)
                self.assertEqual(len(strict.audit.suppressed),1)
                self.assertEqual(strict.audit.conflicting,())

    def test_nested_cue_span_keeps_longer_reviewed_phrase_only(self):
        document,m,base,strict=observed(
            "Eva bilade ner till Umeå.",self.groups["nested"]
        )
        self.assertEqual(base.chosen_sense,"drive")
        self.assertIsNone(strict.chosen_sense)
        self.assertEqual(len(strict.audit.observations),2)
        self.assertEqual(len(strict.audit.accepted),1)
        self.assertEqual(len(strict.audit.suppressed),1)
        self.assertEqual(strict.audit.accepted[0].rule.cue,("ner","till"))
        self.assertEqual(strict.audit.accepted[0].cue_span.surface,"ner till")
        self.assertEqual(strict.audit.document_sha256,document.sha256)
        self.assertEqual(strict.audit.mention,m)

    def test_same_token_competing_senses_suppress_entire_component(self):
        doc,m,base,strict=observed(
            "Eva bilade ner till Umeå.",self.groups["conflict"]
        )
        self.assertEqual(base.chosen_sense,"drive")
        self.assertIsNone(strict.chosen_sense)
        self.assertEqual(len(strict.audit.observations),3)
        self.assertEqual(len(strict.audit.conflicting),2)
        self.assertEqual(len(strict.audit.accepted),1)
        self.assertEqual(len(strict.audit.suppressed),2)
        self.assertEqual(strict.audit.accepted[0].rule.cue,("till",))
        self.assertEqual({x.rule.sense_id for x in strict.audit.conflicting},
                         {"drive","demolish"})
        self.assertEqual(strict.audit.rules_sha256,self.groups["conflict"].source_sha256)

    def test_transitive_span_overlap_is_one_component_not_fake_three_families(self):
        rules=compile_cue_rules((
            CueRule("bilade","drive",("ner",),"after",6,
                    "source_a","reviewer_a"),
            CueRule("bilade","drive",("ner","till"),"after",6,
                    "source_b","reviewer_b"),
            CueRule("bilade","drive",("till",),"after",6,
                    "source_c","reviewer_c"),
            CueRule("bilade","demolish",("upp",),"after",6,
                    "other","other_reviewer"),
        ))
        doc,m,base,strict=observed("Eva bilade ner till Umeå.",rules)
        self.assertEqual(base.chosen_sense,"drive")
        self.assertIsNone(strict.chosen_sense)
        self.assertEqual(len(strict.audit.observations),3)
        self.assertEqual(len(strict.audit.accepted),1)
        self.assertEqual(len(strict.audit.suppressed),2)
        self.assertEqual(strict.audit.accepted[0].rule.cue,("ner","till"))

    def test_cross_sense_transitive_source_component_fails_closed(self):
        rules=compile_cue_rules((
            CueRule("bilade","drive",("ner",),"after",6,
                    "source_a","reviewer_a"),
            CueRule("bilade","drive",("ner","till"),"after",6,
                    "source_b","reviewer_b"),
            CueRule("bilade","demolish",("till",),"after",6,
                    "source_c","reviewer_c"),
            CueRule("bilade","demolish",("upp",),"after",6,
                    "source_d","reviewer_d"),
        ))
        _,_,_,strict=observed("Eva bilade ner till Umeå.",rules)
        self.assertEqual(len(strict.audit.conflicting),3)
        self.assertEqual(len(strict.audit.suppressed),3)
        self.assertEqual(strict.audit.accepted,())
        self.assertTrue(strict.abstained)

    def test_default_and_strict_share_one_original_wsd001_fusion(self):
        doc,m,base,strict=observed(
            "Eva bilade ner till Umeå.",self.groups["base"]
        )
        self.assertIsInstance(strict,RoutedNonoverlappingCueDecision)
        self.assertIsInstance(strict.audit,CueSpanAudit)
        expected=route_evidence(
            doc,m,candidates(self.groups["base"]),
            tuple(x.signal for x in strict.audit.accepted),
        )
        self.assertEqual(strict.routed,expected)
        self.assertEqual(base.routed,expected)
        self.assertEqual(base.chosen_sense,"drive")

    def test_never_treat_external_unanchored_providers_as_independent(self):
        doc=ContextDocument.from_text("Eva bilade ner.")
        m=doc.mentions("bilade")[0]
        with self.assertRaisesRegex(ValueError,"unverified external"):
            route_nonoverlapping_cue_evidence(
                doc,m,candidates(self.groups["base"]),self.groups["base"],
                extra_signals=(EvidenceSignal("drive","other","independent",1.0),),
            )

    def test_stale_spans_invalid_inputs_and_immutable_audit(self):
        doc=ContextDocument.from_text("Åsa 🐎 bilade ner till Umeå.")
        m=doc.mentions("bilade")[0]
        audit=audit_cue_span_overlap(doc,m,self.groups["base"])
        self.assertEqual(audit.document_sha256,doc.sha256)
        self.assertEqual(audit.rules_sha256,self.groups["base"].source_sha256)
        self.assertEqual(pickle.loads(pickle.dumps(audit)),audit)
        with self.assertRaises(FrozenInstanceError):
            audit.accepted=()
        for bad in (
            TextSpan(m.start,m.end,"wrong"),
            TextSpan(m.start,m.start,""),
            TextSpan(True,m.end,"bilade"),
            None,
        ):
            with self.subTest(bad=bad),self.assertRaises((ValueError,TypeError)):
                audit_cue_span_overlap(doc,bad,self.groups["base"])
        with self.assertRaises(TypeError):
            audit_cue_span_overlap(doc,m,None)

    def test_historical_wsd010_44_outputs_not_regressed(self):
        from experiments.anchored_cue_evidence import benchmark as historical
        with patch.dict(os.environ,{"PYTHONHASHSEED":"0"}):
            current=historical.execute()
        self.assertEqual(current["case_count"],44)
        self.assertEqual(
            current["outcomes_sha256"],
            "9d909a3260445b9b0527e4bb20e2a64dc2220b51d6ee7bdb8b4d36eab8257d7d",
        )

    def test_historical_wsd012_56_public_outputs_not_regressed(self):
        from experiments.wsd010_public_transfer import benchmark as historical
        with patch.dict(os.environ,{"PYTHONHASHSEED":"0"}):
            current=historical.run()
        self.assertEqual(current["all_cases"],56)
        self.assertEqual(
            current["full_prediction_sha256"],
            "1295006c0433184f2e9de6592c8bd712d06ed414a0fe953d371ddea654ea7f3c",
        )


if __name__=="__main__":
    unittest.main()
