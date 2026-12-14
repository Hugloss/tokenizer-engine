"""WSD009: authored phrase-level meaning and exact-source safety controls."""

import dataclasses
import unittest

from tokenizer_engine.phrase_expansion import (
    CompiledPhraseTemplates, PhraseExpansionTemplate, render_phrases,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate, render_approved,
    route_evidence,
)


def chosen(document, mention, sense, senses=("figurative", "literal")):
    # Intentional, independently supplied *oracle-like* test evidence. This
    # fixture does NOT demonstrate learned WSD or real-Swedish generalization.
    return route_evidence(
        document, mention,
        tuple(SenseCandidate(value, value) for value in senses),
        (EvidenceSignal(sense, "authored_syntax", "syntax", 2.2),
         EvidenceSignal(sense, "authored_lexicon", "lexicon", 1.0)),
    )


def towel_template():
    return PhraseExpansionTemplate(
        "figurative", "handduken", "gav upp",
        phrase_before=("kastade", "in"),
        required_after=("och", "avslutade"),
        source="authored:WSD009",
    )


class PhraseExpansionTests(unittest.TestCase):
    def test_consumes_entire_idiom_not_only_head_word(self):
        source = "Hon kastade in handduken och avslutade projektet."
        doc = ContextDocument.from_text(source)
        mention, = doc.mentions("handduken")
        route = chosen(doc, mention, "figurative")
        result = render_phrases(doc, (route,), (towel_template(),))
        self.assertEqual(result.original, source)
        self.assertEqual(result.derived, "Hon gav upp och avslutade projektet.")
        record, = result.records
        self.assertTrue(record.applied)
        self.assertEqual(record.original_span.surface, "kastade in handduken")
        self.assertEqual(result.derived[record.new_start:record.new_end], "gav upp")
        self.assertEqual(source.encode("utf-8")[record.old_byte_start:record.old_byte_end],
                         b"kastade in handduken")
        # Historical one-word renderer cannot replace an idiom correctly.
        old = render_approved(doc, (route,), (
            ExpansionTemplate("figurative", "handduken", "gav upp",
                              ("och", "avslutade")),))
        self.assertEqual(old.derived, "Hon kastade in gav upp och avslutade projektet.")

    def test_literal_towel_blocks_wrongly_selected_idiom(self):
        source = "Efter badet kastade hon in handduken i tvättkorgen."
        doc = ContextDocument.from_text(source)
        mention, = doc.mentions("handduken")
        # Deliberately wrong external sense evidence: right guard must reject.
        result = render_phrases(doc, (chosen(doc, mention, "figurative"),),
                                (towel_template(),))
        self.assertEqual(result.derived, source)
        self.assertEqual(result.records[0].reason, "no_approved_template")

    def test_multiple_anchors_in_one_original_keep_correct_coordinates(self):
        source = ("Åsa kastade in handduken och avslutade, men senare "
                  "lade hon handduken i väskan. 🐎")
        doc = ContextDocument.from_text(source)
        first, second = doc.mentions("handduken")
        decisions = (chosen(doc, first, "figurative"),
                     chosen(doc, second, "literal"))
        result = render_phrases(doc, reversed(decisions),
                                CompiledPhraseTemplates((towel_template(),)))
        self.assertEqual(result.derived,
                         "Åsa gav upp och avslutade, men senare lade hon handduken i väskan. 🐎")
        self.assertEqual(tuple(r.reason for r in result.records),
                         ("expanded", "no_approved_template"))
        for record in result.records:
            self.assertEqual(
                source.encode("utf-8")[record.old_byte_start:record.old_byte_end],
                record.original_span.surface.encode("utf-8"))
            rendered = (record.replacement if record.replacement is not None
                        else record.original_span.surface)
            self.assertEqual(result.derived.encode("utf-8")[
                record.new_byte_start:record.new_byte_end], rendered.encode("utf-8"))

    def test_metaphorical_phrase_requires_exact_words(self):
        template = PhraseExpansionTemplate(
            "figurative", "nyckeln", "lösningen på gåtan",
            phrase_after=("till", "gåtan"), source="authored:metaphor")
        accepted = ContextDocument.from_text("Hon fann nyckeln till gåtan.")
        mention, = accepted.mentions("nyckeln")
        result = render_phrases(accepted, (chosen(accepted, mention, "figurative"),), (template,))
        self.assertEqual(result.derived, "Hon fann lösningen på gåtan.")
        self.assertEqual(result.records[0].original_span.surface, "nyckeln till gåtan")
        for text in ("Hon fann nyckeln till dörren.", "Hon fann nyckeln, till gåtan."):
            doc = ContextDocument.from_text(text)
            anchor, = doc.mentions("nyckeln")
            result = render_phrases(doc, (chosen(doc, anchor, "figurative"),), (template,))
            self.assertEqual(result.derived, text)
            self.assertEqual(result.records[0].reason, "no_approved_template")

    def test_swapped_sense_in_same_sentence_not_contaminated_by_other_occurrence(self):
        source = "Jag bilade upp golvet men bilade ner till Italien."
        doc = ContextDocument.from_text(source)
        first, second = doc.mentions("bilade")
        senses = ("bila.demolition", "bila.travel")
        templates = (
            PhraseExpansionTemplate("bila.demolition", "bilade", "mejslade upp",
                                    phrase_after=("upp",)),
            PhraseExpansionTemplate("bila.travel", "bilade", "körde bil till",
                                    phrase_after=("ner", "till")),
        )
        result = render_phrases(
            doc, (chosen(doc, first, "bila.demolition", senses),
                  chosen(doc, second, "bila.travel", senses)), templates)
        self.assertEqual(result.derived,
                         "Jag mejslade upp golvet men körde bil till Italien.")
        self.assertEqual([r.original_span.surface for r in result.records],
                         ["bilade upp", "bilade ner till"])

    def test_required_left_and_right_guards_are_outside_consumed_phrase(self):
        source = "Hon fick kalla fötter strax före förhandlingen."
        doc = ContextDocument.from_text(source)
        mention, = doc.mentions("fötter")
        template = PhraseExpansionTemplate(
            "figurative", "fötter", "tvekade",
            phrase_before=("fick", "kalla"),
            required_before=("Hon",),
            required_after=("strax", "före"),
        )
        result = render_phrases(doc, (chosen(doc, mention, "figurative"),), (template,))
        self.assertEqual(result.derived, "Hon tvekade strax före förhandlingen.")
        self.assertEqual(result.records[0].original_span.surface, "fick kalla fötter")
        # A punctuation boundary blocks a left-side guard.
        changed = ContextDocument.from_text(
            "Hon, fick kalla fötter strax före förhandlingen.")
        new_mention, = changed.mentions("fötter")
        outcome = render_phrases(changed, (chosen(changed, new_mention, "figurative"),),
                                 (template,))
        self.assertEqual(outcome.derived, changed.text)

    def test_conflicting_phrases_fail_closed(self):
        doc = ContextDocument.from_text("Hon kastade in handduken och avslutade.")
        mention, = doc.mentions("handduken")
        same = dataclasses.replace(towel_template(), replacement="slutade försöka")
        result = render_phrases(doc, (chosen(doc, mention, "figurative"),),
                                (towel_template(), same))
        self.assertEqual(result.derived, doc.text)
        self.assertEqual(result.records[0].reason, "conflicting_templates")

    def test_overlapping_phrases_and_repeated_mentions_rejected(self):
        doc = ContextDocument.from_text("Hon kastade in handduken och avslutade.")
        head, = doc.mentions("kastade")
        tail, = doc.mentions("handduken")
        templates = (towel_template(),
                     PhraseExpansionTemplate("figurative", "kastade", "gav upp",
                                             phrase_after=("in", "handduken")))
        decisions = (chosen(doc, head, "figurative"), chosen(doc, tail, "figurative"))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            render_phrases(doc, decisions, templates)
        with self.assertRaisesRegex(ValueError, "repeated"):
            render_phrases(doc, (decisions[1], decisions[1]), templates)

    def test_document_hash_and_source_exactness_reject_stale_decision(self):
        a = ContextDocument.from_text("Hon kastade in handduken och avslutade.")
        b = ContextDocument.from_text("Hon kastade in handduken i tvätten.")
        mention, = a.mentions("handduken")
        decision = chosen(a, mention, "figurative")
        with self.assertRaisesRegex(ValueError, "stale"):
            render_phrases(b, (decision,), (towel_template(),))
        # A caller who deliberately forges an identity hash is outside the
        # provenance guarantee, as with the existing ContextDocument API.

    def test_abstention_preserves_original(self):
        doc = ContextDocument.from_text("Hon kastade in handduken och avslutade.")
        mention, = doc.mentions("handduken")
        no_votes = route_evidence(doc, mention, (
            SenseCandidate("figurative", "gav upp"),
            SenseCandidate("literal", "handduk"),
        ), ())
        self.assertTrue(no_votes.decision.abstained)
        result = render_phrases(doc, (no_votes,), (towel_template(),))
        self.assertEqual(result.derived, doc.text)
        self.assertEqual(result.records[0].reason, "abstained")

    def test_readonly_compile_and_guard_specific_source_id(self):
        a = towel_template()
        b = dataclasses.replace(a, required_after=("och", "återvände"))
        first = CompiledPhraseTemplates((a,))
        again = CompiledPhraseTemplates((a,))
        changed = CompiledPhraseTemplates((b,))
        self.assertEqual(first.source_sha256, again.source_sha256)
        self.assertNotEqual(first.source_sha256, changed.source_sha256)
        self.assertEqual(first.for_mention("figurative", "handduken"), (a,))
        self.assertEqual(first.for_mention("literal", "handduken"), ())
        with self.assertRaises(TypeError):
            first.by_key[("figurative", "handduken")] = ()

    def test_malformed_templates_rejected(self):
        valid = towel_template()
        broken = (
            dataclasses.replace(valid, phrase_before=["kastade", "in"]),
            dataclasses.replace(valid, required_after=("och!",)),
            dataclasses.replace(valid, replacement=" gav upp"),
            dataclasses.replace(valid, replacement="gav\nupp"),
            dataclasses.replace(valid, focus_surface="hand duken"),
            dataclasses.replace(valid, sense_id=""),
            dataclasses.replace(valid, replacement="\ud800"),
            dataclasses.replace(valid, phrase_after=tuple("x" for _ in range(17))),
        )
        for template in broken:
            with self.subTest(template=repr(template)), self.assertRaises((ValueError, TypeError)):
                CompiledPhraseTemplates((template,))


    def test_unicode_vertical_separators_never_join_idiom_words(self):
        template = towel_template()
        for separator in ("\\n", "\\r\\n", "\\u0085", "\\u2028", "\\u2029"):
            with self.subTest(separator=repr(separator)):
                doc = ContextDocument.from_text(
                    "Hon kastade in" + separator +
                    "handduken och avslutade projektet.")
                mention, = doc.mentions("handduken")
                route = chosen(doc, mention, "figurative")
                result = render_phrases(doc, (route,), (template,))
                self.assertEqual(result.derived, doc.text)
                self.assertEqual(result.records[0].reason,
                                 "no_approved_template")

    def test_unicode_horizontal_spacing_remains_exact_and_reversible(self):
        source = "Hon kastade\\u00a0in\\u00a0handduken och avslutade projektet."
        doc = ContextDocument.from_text(source)
        mention, = doc.mentions("handduken")
        route = chosen(doc, mention, "figurative")
        result = render_phrases(doc, (route,), (towel_template(),))
        self.assertEqual(result.derived, "Hon gav upp och avslutade projektet.")
        self.assertEqual(result.original, source)
        record, = result.records
        self.assertEqual(record.original_span.surface,
                         "kastade\\u00a0in\\u00a0handduken")
        self.assertEqual(source.encode("utf-8")[
            record.old_byte_start:record.old_byte_end],
            record.original_span.surface.encode("utf-8"))

    def test_unicode_control_characters_in_reviewed_data_are_rejected(self):
        base = towel_template()
        malformed = (
            dataclasses.replace(base, source="reviewed\\u2028split"),
            dataclasses.replace(base, source="reviewed\\u0085split"),
            dataclasses.replace(base, sense_id="idiom\\u2029bad"),
            dataclasses.replace(base, replacement="gav\\u2028upp"),
            dataclasses.replace(base, replacement="gav\\u0085upp"),
        )
        for template in malformed:
            with self.subTest(template=repr(template)), self.assertRaises(ValueError):
                CompiledPhraseTemplates((template,))


if __name__ == "__main__":
    unittest.main()
