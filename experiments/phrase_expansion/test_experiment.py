"""Independent experiment-local WSD009 checks; no learning from test labels."""

import unittest

from tokenizer_engine.phrase_expansion import PhraseExpansionTemplate, render_phrases
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument, EvidenceSignal, route_evidence


class PhraseExperimentVerification(unittest.TestCase):
    def test_phrase_consumption_and_original_byte_identity(self):
        doc = ContextDocument.from_text("Åsa kastade in handduken och avslutade.")
        mention, = doc.mentions("handduken")
        route = route_evidence(
            doc, mention,
            (SenseCandidate("idiom", "gav upp"), SenseCandidate("literal", "handduk")),
            (EvidenceSignal("idiom", "approved_syntax", "syntax", 2.2),
             EvidenceSignal("idiom", "approved_lexicon", "lexicon", 1.0)))
        template = PhraseExpansionTemplate(
            "idiom", "handduken", "gav upp", phrase_before=("kastade", "in"),
            required_after=("och", "avslutade"))
        result = render_phrases(doc, (route,), (template,))
        self.assertEqual(result.derived, "Åsa gav upp och avslutade.")
        record, = result.records
        self.assertEqual(record.original_span.surface, "kastade in handduken")
        self.assertEqual(doc.text.encode("utf-8")[record.old_byte_start:record.old_byte_end],
                         "kastade in handduken".encode("utf-8"))

    def test_unmatched_guard_abstains_even_given_wrong_sense(self):
        doc = ContextDocument.from_text("Åsa kastade in handduken i väskan.")
        mention, = doc.mentions("handduken")
        route = route_evidence(
            doc, mention,
            (SenseCandidate("idiom", "gav upp"), SenseCandidate("literal", "handduk")),
            (EvidenceSignal("idiom", "approved_syntax", "syntax", 2.2),
             EvidenceSignal("idiom", "approved_lexicon", "lexicon", 1.0)))
        template = PhraseExpansionTemplate(
            "idiom", "handduken", "gav upp", phrase_before=("kastade", "in"),
            required_after=("och", "avslutade"))
        result = render_phrases(doc, (route,), (template,))
        self.assertEqual(result.derived, doc.text)
        self.assertEqual(result.records[0].reason, "no_approved_template")


if __name__ == "__main__":
    unittest.main()
