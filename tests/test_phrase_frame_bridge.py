"""WSD009 integration with the already-merged WSD008 evidence adapter.

These are reviewed, authored fixtures. They do not demonstrate statistical
Swedish word-sense generalization or two empirically independent providers.
"""

import unittest

from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
from tokenizer_engine.phrase_expansion import PhraseExpansionTemplate, render_phrases
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence,
)


CANDIDATES = (
    SenseCandidate("give_up", "gav upp"),
    SenseCandidate("literal_towel", "handduk"),
)
IDIOM = PhraseExpansionTemplate(
    "give_up", "handduken", "gav upp",
    phrase_before=("kastade", "in"),
    required_after=("och", "avslutade"),
    source="authored:WSD009",
)


def approved_frames():
    return ContextFrameIndex((
        ContextFrame(
            "idiom:give-up", "give_up", "handduken", "reviewed_phrase",
            "authored:WSD009", before=("kastade", "in"),
            cue_after_any=("avslutade",), strength=2.2,
        ),
    ))


class ContextFramePhraseIntegrationTests(unittest.TestCase):
    def test_exact_context_frame_needs_additional_family_before_full_rewrite(self):
        doc = ContextDocument.from_text(
            "Hon kastade in handduken och avslutade projektet.")
        mention, = doc.mentions("handduken")
        evidence = approved_frames().match(doc, mention)
        self.assertEqual(evidence.reason, "matched")
        self.assertEqual(evidence.matched_senses, ("give_up",))
        self.assertEqual(len(evidence.signals), 1)
        one_family = route_evidence(doc, mention, CANDIDATES, evidence.signals)
        self.assertTrue(one_family.decision.abstained)
        self.assertEqual(one_family.decision.reason, "too_few_sources")
        self.assertEqual(render_phrases(doc, (one_family,), (IDIOM,)).derived,
                         doc.text)
        # Second source is deliberately authored to demonstrate the policy,
        # not verified as independent statistical evidence on unseen data.
        second = EvidenceSignal("give_up", "reviewed_lexicon",
                                "reviewed_lexicon", 1.0)
        chosen = route_evidence(
            doc, mention, CANDIDATES, evidence.signals + (second,))
        self.assertEqual(chosen.chosen_sense, "give_up")
        outcome = render_phrases(doc, (chosen,), (IDIOM,))
        self.assertEqual(outcome.derived,
                         "Hon gav upp och avslutade projektet.")
        self.assertEqual(outcome.records[0].original_span.surface,
                         "kastade in handduken")
        self.assertEqual(outcome.original, doc.text)
        self.assertEqual(evidence.document_sha256, doc.sha256)

    def test_literal_towel_has_no_figurative_cue_and_cannot_rewrite(self):
        doc = ContextDocument.from_text(
            "Hon kastade in handduken i tvättkorgen.")
        mention, = doc.mentions("handduken")
        evidence = approved_frames().match(doc, mention)
        self.assertTrue(evidence.abstained)
        self.assertEqual(evidence.signals, ())
        chosen = route_evidence(
            doc, mention, CANDIDATES,
            evidence.signals + (
                EvidenceSignal("give_up", "reviewed_lexicon",
                               "reviewed_lexicon", 1.0),
            ))
        self.assertTrue(chosen.decision.abstained)
        self.assertEqual(render_phrases(doc, (chosen,), (IDIOM,)).derived,
                         doc.text)

    def test_line_break_never_joins_reviewed_idiom_even_with_forced_sense(self):
        for separator in ("\n", "\r\n"):
            with self.subTest(separator=repr(separator)):
                doc = ContextDocument.from_text(
                    "Hon kastade in" + separator +
                    "handduken och avslutade projektet.")
                mention, = doc.mentions("handduken")
                evidence = approved_frames().match(doc, mention)
                self.assertEqual(evidence.reason, "no_match")
                route = route_evidence(doc, mention, CANDIDATES, (
                    EvidenceSignal("give_up", "syntax", "syntax", 2.2),
                    EvidenceSignal("give_up", "lexicon", "lexicon", 1.0),
                ))
                self.assertEqual(route.chosen_sense, "give_up")
                # Renderer has its own independent surface safety gate.
                output = render_phrases(doc, (route,), (IDIOM,))
                self.assertEqual(output.records[0].reason,
                                 "no_approved_template")
                self.assertEqual(output.derived, doc.text)

    def test_newline_between_guard_and_phrase_also_blocks(self):
        template = PhraseExpansionTemplate(
            "give_up", "handduken", "gav upp",
            phrase_before=("kastade", "in"),
            required_before=("Hon",),
            required_after=("och", "avslutade"),
        )
        for before in ("Hon kastade in", "Hon\nkastade in",
                       "Hon kastade in\n"):
            doc = ContextDocument.from_text(
                before + (" " if before[-1] != "\n" else "") +
                "handduken och avslutade.")
            mention, = doc.mentions("handduken")
            route = route_evidence(doc, mention, CANDIDATES, (
                EvidenceSignal("give_up", "syntax", "syntax", 2.2),
                EvidenceSignal("give_up", "lexicon", "lexicon", 1.0),
            ))
            output = render_phrases(doc, (route,), (template,))
            self.assertEqual(
                output.records[0].applied,
                before == "Hon kastade in",
                msg=repr(before),
            )


if __name__ == "__main__":
    unittest.main()
