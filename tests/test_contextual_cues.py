"""EXP050 — Source-bound contextual cues, no automatic synonym guessing."""

from dataclasses import FrozenInstanceError, replace
import pickle
import unittest

from tokenizer_engine.contextual_cues import (
    CueRule, collect_cue_evidence, compile_cue_rules, route_cue_evidence,
)
from tokenizer_engine.sense_fusion import SenseCandidate, TextSpan
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate, render_approved,
)


def rule(focus, sense, cue, side, family, *, match="exact", within_words=6):
    return CueRule(
        focus, sense, tuple(cue), side, within_words,
        family, "reviewed_test", match, 1.0, "test_authored",
    )


RULES = compile_cue_rules((
    rule("bilade", "drive", ("ner",), "after", "motion"),
    rule("bilade", "drive", ("till",), "after", "destination"),
    rule("bilade", "demolish", ("upp",), "after", "particle"),
    rule("bilade", "demolish", ("golvet",), "after", "object",match="suffix"),
    rule("nyckeln", "physical_key", ("i",), "after", "location"),
    rule("nyckeln", "physical_key", ("låset",), "after", "lock"),
    rule("nyckeln", "solution", ("till",), "after", "relation"),
    rule("nyckeln", "solution", ("gåtan",), "after", "puzzle"),
))

CANDIDATES = (
    SenseCandidate("drive", "travel by car"),
    SenseCandidate("demolish", "break concrete"),
)


def mention(document, surface, occurrence=0):
    return document.mentions(surface)[occurrence]


class ContextCueTests(unittest.TestCase):
    def test_same_sentence_opposite_senses_are_local(self):
        for text in (
            "Eva bilade ner till Lund, men Bo bilade upp köksgolvet.",
            "Eva bilade ner till Lund och Bo bilade upp köksgolvet.",
        ):
            doc=ContextDocument.from_text(text)
            first,second=doc.mentions("bilade")
            a=route_cue_evidence(doc,first,CANDIDATES,RULES)
            b=route_cue_evidence(doc,second,CANDIDATES,RULES)
            self.assertEqual((a.chosen_sense,b.chosen_sense),("drive","demolish"))
            self.assertEqual(len(a.observations),2)
            self.assertEqual(len(b.observations),2)
            self.assertEqual(a.routed.text_sha256,doc.sha256)
            self.assertEqual(b.routed.text_sha256,doc.sha256)
            self.assertEqual(a.rules_sha256,b.rules_sha256)
            self.assertTrue(all(x.cue_span.end<=second.start for x in a.observations))
            self.assertTrue(all(x.cue_span.start>=second.end for x in b.observations))

    def test_compound_suffix_is_explicit_only_and_others_remain_exact(self):
        doc=ContextDocument.from_text("Hon bilade upp köksgolvet.")
        m=mention(doc,"bilade")
        self.assertEqual(route_cue_evidence(doc,m,CANDIDATES,RULES).chosen_sense,
                         "demolish")
        found=collect_cue_evidence(doc,m,RULES)
        suffix=next(x for x in found if x.rule.match=="suffix")
        self.assertEqual(suffix.cue_span.surface,"köksgolvet")
        self.assertEqual(doc.text[suffix.cue_span.start:suffix.cue_span.end],
                         suffix.cue_span.surface)
        self.assertEqual(len(doc.text[:suffix.cue_span.start].encode("utf-8")),
                         suffix.byte_start)
        self.assertEqual(len(doc.text[:suffix.cue_span.end].encode("utf-8")),
                         suffix.byte_end)
        exact=compile_cue_rules((
            rule("bilade","demolish",("upp",),"after","particle"),
            rule("bilade","demolish",("golvet",),"after","object"),
        ))
        self.assertEqual(len(collect_cue_evidence(doc,m,exact)),1)
        self.assertIsNone(route_cue_evidence(doc,m,CANDIDATES,exact).chosen_sense)

    def test_punctuation_and_focus_mentions_are_hard_evidence_boundaries(self):
        doc=ContextDocument.from_text(
            "Hon nämnde golvet, men Eva bilade ner till Lund."
        )
        m=mention(doc,"bilade")
        self.assertEqual(route_cue_evidence(doc,m,CANDIDATES,RULES).chosen_sense,
                         "drive")
        doc=ContextDocument.from_text(
            "Eva bilade ner till Lund och Bo bilade upp köksgolvet"
        )
        a,b=doc.mentions("bilade")
        self.assertNotEqual(
            [x.rule.sense_id for x in collect_cue_evidence(doc,a,RULES)],
            [x.rule.sense_id for x in collect_cue_evidence(doc,b,RULES)],
        )

    def test_missing_support_ambiguous_abstains_instead_of_guessing(self):
        for text in (
            "Han bilade i natt.", "Han bilade upp.", "Han bilade upp till fjällen."
        ):
            doc=ContextDocument.from_text(text)
            result=route_cue_evidence(doc,mention(doc,"bilade"),CANDIDATES,RULES)
            self.assertIsNone(result.chosen_sense)
            self.assertTrue(result.abstained)

    def test_conflicting_local_evidence_abstains(self):
        doc=ContextDocument.from_text("Han bilade ner till upp köksgolvet.")
        decision=route_cue_evidence(doc,mention(doc,"bilade"),CANDIDATES,RULES)
        self.assertEqual(len(decision.observations),4)
        self.assertTrue(decision.abstained)
        self.assertEqual(decision.routed.decision.reason,"conflicting_evidence")

    def test_correlated_evidence_family_does_not_count_twice(self):
        repeated=compile_cue_rules((
            rule("bilade","drive",("ner",),"after","same_family"),
            rule("bilade","drive",("till",),"after","same_family"),
        ))
        doc=ContextDocument.from_text("Vi bilade ner till stugan.")
        result=route_cue_evidence(doc,mention(doc,"bilade"),CANDIDATES,repeated)
        self.assertEqual(len(result.observations),2)
        self.assertEqual(len(result.routed.collapsed_evidence),1)
        self.assertTrue(result.abstained)

    def test_extra_independent_signal_explicit_and_never_implicit(self):
        doc=ContextDocument.from_text("Han bilade ner.")
        m=mention(doc,"bilade")
        self.assertIsNone(route_cue_evidence(doc,m,CANDIDATES,RULES).chosen_sense)
        external=EvidenceSignal("drive","external_reviewed","independent",1.0)
        got=route_cue_evidence(
            doc,m,CANDIDATES,RULES,extra_signals=(external,)
        )
        self.assertEqual(got.chosen_sense,"drive")
        self.assertEqual(len(got.routed.raw_signals),2)
        self.assertEqual(got.routed.raw_signals[-1],external)

    def test_multiword_cue_must_be_contiguous(self):
        rules=compile_cue_rules((
            rule("fil","computer_file",("laddade","upp"),"before","upload"),
            rule("fil","computer_file",("molnet",),"after","cloud"),
        ))
        options=(SenseCandidate("computer_file","digital"),
                 SenseCandidate("cultured_milk","dairy"))
        good=ContextDocument.from_text("Hon laddade upp en fil till molnet.")
        bad=ContextDocument.from_text("Hon laddade sällan upp en fil till molnet.")
        self.assertEqual(
            route_cue_evidence(good,mention(good,"fil"),options,rules).chosen_sense,
            "computer_file"
        )
        self.assertIsNone(
            route_cue_evidence(bad,mention(bad,"fil"),options,rules).chosen_sense
        )

    def test_unicode_and_empty_outside_word_spans(self):
        doc=ContextDocument.from_text("🐎 å\\x00 bilade ner till Öland.")
        m=mention(doc,"bilade")
        result=route_cue_evidence(doc,m,CANDIDATES,RULES)
        self.assertEqual(result.chosen_sense,"drive")
        self.assertTrue(all(
            len(doc.text[:x.cue_span.start].encode("utf-8"))==x.byte_start
            for x in result.observations
        ))
        self.assertEqual(len(result.routed.decision.scores),2)

    def test_unknown_focus_preserves_abstention_and_original_text(self):
        doc=ContextDocument.from_text("Hon nämnde en fil.")
        # No rules apply to fil; using original candidate set still yields
        # default conservative no-evidence abstention.
        m=mention(doc,"fil")
        result=route_cue_evidence(doc,m,CANDIDATES,RULES)
        self.assertEqual(result.observations,())
        self.assertIsNone(result.chosen_sense)
        self.assertEqual(result.routed.decision.reason,"no_evidence")
        self.assertEqual(doc.text,"Hon nämnde en fil.")

    def test_invalid_forged_rule_and_candidate_fail_closed(self):
        for invalid in (
            rule("bilade","drive",("upp",),"left","motion"),
            rule("bilade","drive",("golvet",),"after","object",match="suffix",
                 within_words=0),
            rule("bilade","drive",("i",),"after","object",match="suffix"),
            replace(RULES.rules[0],strength=float("nan")),
            replace(RULES.rules[0],within_words=True),
            replace(RULES.rules[0],focus="x y"),
            replace(RULES.rules[0],cue=("\\ud800",)),
        ):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                compile_cue_rules((invalid,))
        with self.assertRaises(ValueError):
            compile_cue_rules((RULES.rules[0],RULES.rules[0]))
        with self.assertRaises(TypeError):
            compile_cue_rules(None)
        doc=ContextDocument.from_text("Hon bilade ner till Lund.")
        m=mention(doc,"bilade")
        for bad in (TextSpan(True,m.end,m.surface),
                    TextSpan(m.start,m.end,"wrong"),
                    TextSpan(m.start,m.start,""),
                    None,42):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                collect_cue_evidence(doc,bad,RULES)
        with self.assertRaises(ValueError):
            route_cue_evidence(doc,m,(SenseCandidate("drive","travel"),
                                      SenseCandidate("unknown","unknown")),RULES)

    def test_rule_immutability_pickle_and_stable_fingerprint(self):
        same=compile_cue_rules(reversed(RULES.rules))
        self.assertEqual(same.source_sha256,RULES.source_sha256)
        self.assertEqual(same,RULES)
        self.assertEqual(pickle.loads(pickle.dumps(same)),same)
        with self.assertRaises(FrozenInstanceError):
            RULES.source_sha256="garbage"
        with self.assertRaises(FrozenInstanceError):
            RULES.rules=()
        self.assertEqual(RULES.for_surface("BILADE"),RULES.for_surface("bilade"))

    def test_wsd008_frame_evidence_can_support_one_independent_cue(self):
        from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
        doc=ContextDocument.from_text("Eva bilade ner.")
        m=mention(doc,"bilade")
        one_rule=compile_cue_rules((
            rule("bilade","drive",("ner",),"after","motion"),
        ))
        alone=route_cue_evidence(doc,m,CANDIDATES,one_rule)
        self.assertIsNone(alone.chosen_sense)
        frames=ContextFrameIndex((
            ContextFrame("syntax.reviewed","drive","bilade",
                         "syntax_review","independent_author_review",
                         after=("ner",),strength=1.0),
        ))
        source=frames.match(doc,m)
        self.assertEqual(source.document_sha256,doc.sha256)
        self.assertEqual(source.mention,m)
        self.assertEqual(source.reason,"matched")
        combined=route_cue_evidence(
            doc,m,CANDIDATES,one_rule,extra_signals=source.signals,
        )
        self.assertEqual(combined.chosen_sense,"drive")
        self.assertEqual(
            {s.source for s in combined.routed.collapsed_evidence},
            {"motion","syntax_review"},
        )

    def test_wsd008_correlated_cue_family_cannot_fake_independent_support(self):
        from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
        doc=ContextDocument.from_text("Eva bilade ner.")
        m=mention(doc,"bilade")
        one_rule=compile_cue_rules((
            rule("bilade","drive",("ner",),"after","motion"),
        ))
        # Different provider IDs do not make a correlated observation
        # independent when both sources declare the SAME family.
        frame=ContextFrameIndex((
            ContextFrame("duplicate.motion","drive","bilade",
                         "motion","shared_source_family",
                         after=("ner",),strength=1.0),
        )).match(doc,m)
        combined=route_cue_evidence(
            doc,m,CANDIDATES,one_rule,extra_signals=frame.signals,
        )
        self.assertEqual(len(combined.routed.raw_signals),2)
        self.assertEqual(len(combined.routed.collapsed_evidence),1)
        self.assertIsNone(combined.chosen_sense)

    def test_original_render_approved_separate_and_cannot_infer_synonyms(self):
        doc=ContextDocument.from_text("Han bilade ner till Lund.")
        result=route_cue_evidence(doc,mention(doc,"bilade"),CANDIDATES,RULES)
        self.assertEqual(result.chosen_sense,"drive")
        # No reviewed templates: the original sentence is not rewritten,
        # regardless of how strongly the caller's evidence selected a sense.
        rendered=render_approved(doc,[result.routed],())
        self.assertEqual(rendered.original,doc.text)
        self.assertEqual(rendered.derived,doc.text)
        self.assertFalse(any(x.applied for x in rendered.records))


if __name__=="__main__":
    unittest.main()
