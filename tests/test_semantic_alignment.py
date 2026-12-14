"""WSD011: authored, non-trained direct lexical meaning safety tests."""

from dataclasses import replace
import unittest

from experiments.sense_lexicon.fixture import build_toy, RECORDS, FORMS, LINKS, PROVENANCE
from tokenizer_engine.semantic_alignment import compare_selected_senses
from tokenizer_engine.sense_fusion import SenseCandidate, TextSpan
from tokenizer_engine.sense_lexicon import SenseLexicon, SenseRelation
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence,
)


def selected(text, focus, sense):
    doc = ContextDocument.from_text(text)
    mention, = doc.mentions(focus)
    candidates = (SenseCandidate(sense, "reviewed sample " + sense),
                  SenseCandidate("other_candidate", "other"))
    votes = (EvidenceSignal(sense, "author", "syntax_review", 2.2),
             EvidenceSignal(sense, "second", "lexicon_review", 1.0))
    return doc, route_evidence(doc, mention, candidates, votes)


def align(a, b, lexicon=None):
    if lexicon is None:
        lexicon = build_toy()
    return compare_selected_senses(lexicon, *a, *b)


class SenseAlignmentTests(unittest.TestCase):
    def test_device_mouse_and_datormus_are_direct_synonyms(self):
        a = selected("Jag använde en mus vid datorn.", "mus", "mus.device")
        b = selected("Jag köpte en datormus i butiken.", "datormus", "datormus.device")
        original_a = a[0].text
        original_b = b[0].text
        result = align(a, b)
        self.assertTrue(result.equivalent)
        self.assertEqual(result.reason, "direct_reviewed_synonym")
        self.assertEqual(result.direction, "left_to_right")
        self.assertEqual(len(result.direct_edges), 1)
        self.assertEqual(result.direct_edges[0].kind, "synonym")
        self.assertEqual(result.direct_edges[0].provenance, PROVENANCE)
        reverse = align(b, a)
        self.assertTrue(reverse.equivalent)
        self.assertEqual(reverse.direction, "right_to_left")
        self.assertEqual(a[0].text, original_a)
        self.assertEqual(b[0].text, original_b)
        self.assertEqual(result.left_source_sha256, a[0].sha256)
        self.assertEqual(result.right_source_sha256, b[0].sha256)
        self.assertEqual(result.lexicon_sha256, build_toy().source_sha256)

    def test_same_attested_sense_is_identical_in_two_contexts(self):
        a = selected("Jag använder mus till datorn.", "mus", "mus.device")
        b = selected("Den här mus passar datorn.", "mus", "mus.device")
        result = align(a, b)
        self.assertEqual(result.verdict, "equivalent")
        self.assertEqual(result.reason, "identical_attested_sense")
        self.assertEqual(result.direction, "none")
        self.assertEqual(result.direct_edges, ())

    def test_two_meanings_of_bila_are_different_without_guessing_from_surface(self):
        travel = selected("Jag bilade ner till Europa.", "bilade", "bila.travel")
        demolish = selected("Jag bilade upp golvet.", "bilade", "bila.demolition")
        report = align(travel, demolish)
        self.assertEqual(report.verdict, "different")
        self.assertEqual(report.reason, "distinct_attested_senses_of_same_lemma")
        self.assertFalse(report.equivalent)
        self.assertEqual(report.left_mention.surface, report.right_mention.surface)

    def test_physician_synonym_is_not_the_academic_title(self):
        doctor = selected("Doktorn behandlade patienten.", "Doktorn", "doktor.physician")
        physician = selected("Jag ringde en läkare.", "läkare", "lakare.physician")
        # Lexicon intentionally exact: the toy fixture lists "doktor", not
        # capitalized "Doktorn". This is an abstention, never a guess.
        self.assertEqual(align(doctor, physician).reason, "unattested_sense_or_surface")
        doctor = selected("En doktor behandlade patienten.", "doktor", "doktor.physician")
        self.assertTrue(align(doctor, physician).equivalent)
        academic = selected("En doktor försvarade avhandlingen.", "doktor", "doktor.academic")
        self.assertEqual(align(academic, physician).verdict, "abstain")
        self.assertEqual(align(academic, doctor).verdict, "different")

    def test_broader_related_and_derivational_links_not_approved_synonyms(self):
        for a,b in (
            (selected("Jag såg en mus i buren.", "mus", "mus.animal"),
             selected("Vi hittade en gnagare.", "gnagare", "gnagare.animal")),
            (selected("En doktor forskade.", "doktor", "doktor.academic"),
             selected("En forskare skrev en artikel.", "forskare", "forskare.academic")),
            (selected("Vi gjorde en plockning.", "plockning", "plockning.noun"),
             selected("Vi måste plocka bär.", "plocka", "plocka.verb")),
        ):
            with self.subTest(a=a[1].chosen_sense,b=b[1].chosen_sense):
                result = align(a,b)
                self.assertEqual(result.verdict, "related_not_equivalent")
                self.assertEqual(result.reason, "direct_non_synonym_relation")
                self.assertTrue(result.direct_edges)
                self.assertTrue(all(x.kind != "synonym" for x in result.direct_edges))

    def test_transitive_a_to_c_never_inferred_as_synonym(self):
        a = selected("Vi sa alfa.", "alfa", "chain.a")
        b = selected("Vi sa beta.", "beta", "chain.b")
        c = selected("Vi sa gamma.", "gamma", "chain.c")
        self.assertTrue(align(a, b).equivalent)
        self.assertTrue(align(b, c).equivalent)
        report = align(a, c)
        self.assertTrue(report.abstained)
        self.assertEqual(report.reason, "no_direct_reviewed_equivalence")
        self.assertEqual(report.direct_edges, ())

    def test_no_link_between_different_lemmas_is_unknown_not_negative(self):
        animal = selected("En mus satt vid buren.", "mus", "mus.animal")
        device = selected("Hon använde en datormus.", "datormus", "datormus.device")
        report = align(animal, device)
        self.assertEqual(report.verdict, "abstain")
        self.assertFalse(report.equivalent)

    def test_unselected_and_unattested_surface_fail_closed(self):
        a = selected("Jag använder mus till datorn.", "mus", "mus.device")
        b = selected("En datormus fungerar.", "datormus", "datormus.device")
        abstained = replace(a[1], decision=replace(a[1].decision, chosen_sense=None,
                                                  paraphrase=None, reason="low_support"))
        self.assertEqual(align((a[0], abstained), b).reason, "unselected_sense")
        forged = selected("Jag köpte en varg.", "varg", "mus.device")
        self.assertEqual(align(forged, b).reason, "unattested_sense_or_surface")
        unknown_id = selected("Jag använde mus.", "mus", "invented_sense_id")
        self.assertEqual(align(unknown_id, b).reason, "unattested_sense_or_surface")

    def test_stale_document_hash_and_forged_span_hard_error(self):
        a = selected("Vi såg en mus.", "mus", "mus.animal")
        b = selected("En mus kom förbi.", "mus", "mus.animal")
        bad = replace(a[1], text_sha256="f" * 64)
        with self.assertRaisesRegex(ValueError, "different source"):
            align((a[0], bad), b)
        false_span = TextSpan(a[1].decision.mention.start,
                              a[1].decision.mention.end, "Mus")
        forged = replace(a[1], decision=replace(a[1].decision, mention=false_span))
        with self.assertRaisesRegex(ValueError, "mention"):
            align((a[0], forged), b)

    def test_conflicting_direct_relation_kinds_fail_closed(self):
        additional = SenseRelation("mus.device", "datormus.device", "related", PROVENANCE)
        contradictory = SenseLexicon(RECORDS, FORMS, (*LINKS, additional))
        a = selected("En mus anslöts till datorn.", "mus", "mus.device")
        b = selected("Jag köpte en datormus.", "datormus", "datormus.device")
        report = align(a, b, lexicon=contradictory)
        self.assertEqual(report.verdict, "abstain")
        self.assertEqual(report.reason, "conflicting_direct_relation_kinds")
        self.assertEqual({e.kind for e in report.direct_edges}, {"related", "synonym"})
        reverse = SenseRelation("datormus.device", "mus.device", "synonym", PROVENANCE)
        symmetric = SenseLexicon(RECORDS, FORMS, (*LINKS, reverse))
        match = align(a, b, lexicon=symmetric)
        self.assertEqual(match.verdict, "equivalent")
        self.assertEqual(match.direction, "both")
        self.assertEqual(len(match.direct_edges), 2)


if __name__ == "__main__":
    unittest.main()
