"""Context evidence reuse: exact words/bytes and reviewed template indexes."""

import dataclasses
import unittest

from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    CompiledExpansionTemplates, ContextDocument, EvidenceSignal,
    ExpansionTemplate, render_approved, route_evidence,
)


CANDIDATES = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "mejslade"))


def evidence(sense):
    return (EvidenceSignal(sense, "dep", "syntax", 2.2),
            EvidenceSignal(sense, "dict", "lexicon", 1.8))


class ContextReuseTests(unittest.TestCase):
    def test_surface_index_matches_original_scan_and_preserves_unicode(self):
        text = "Straße STRASSE straße bilade BILADE 🐎\x00."
        doc = ContextDocument.from_text(text)
        for surface in ("straße", "STRASSE", "Bilade", "bilade", "häst"):
            expected = tuple(w for w in doc.words
                             if w.surface.casefold() == surface.casefold())
            self.assertEqual(doc.mentions(surface), expected)
        self.assertEqual(len(doc.mentions("strasse")), 3)
        self.assertEqual(doc.surface_index["strasse"], doc.mentions("straße"))
        self.assertEqual(doc.byte_offsets[-1], len(text.encode("utf-8")))
        self.assertEqual(doc.word_start_index[doc.mentions("bilade")[0].start], 3)
        with self.assertRaises(TypeError):
            doc.surface_index["x"] = ()
        with self.assertRaises(TypeError):
            doc.word_start_index[0] = 123

    def test_direct_construction_legacy_fallback(self):
        doc = ContextDocument.from_text("Bilade och bilade.")
        legacy = dataclasses.replace(doc, surface_index=None)
        self.assertEqual(legacy.mentions("bilade"), doc.mentions("bilade"))

    def test_following_words_does_not_slice_entire_remaining_sentence(self):
        class NoSlices(tuple):
            def __getitem__(self, value):
                if isinstance(value, slice):
                    raise AssertionError("copied the remaining sentence")
                return super().__getitem__(value)

        doc = ContextDocument.from_text("Jag bilade ner till Europa.")
        no_slices = dataclasses.replace(doc, words=NoSlices(doc.words))
        mention, = no_slices.mentions("bilade")
        self.assertEqual(no_slices.following_words(mention, 2), ("ner", "till"))
        self.assertEqual(no_slices.following_words(mention, 16), ("ner", "till", "Europa"))

    def test_compiled_templates_match_legacy_exactly(self):
        text = "Jag bilade upp golvet och bilade ner till Europa."
        doc = ContextDocument.from_text(text)
        left, right = doc.mentions("bilade")
        decisions = (route_evidence(doc, left, CANDIDATES, evidence("demolition")),
                     route_evidence(doc, right, CANDIDATES, evidence("travel")))
        templates = (
            ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
            ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
            ExpansionTemplate("travel", "bilade", "reste", ("genom",)),
        )
        compiled = CompiledExpansionTemplates(templates)
        before = render_approved(doc, decisions, templates)
        after = render_approved(doc, decisions, compiled)
        self.assertEqual(before, after)
        self.assertEqual(after.derived, "Jag mejslade upp golvet och körde bil ner till Europa.")
        self.assertEqual(compiled.for_mention("travel", "bilade"), templates[1:])
        self.assertEqual(compiled.for_mention("travel", "annat"), ())
        self.assertEqual(len(compiled.source_sha256), 64)
        self.assertEqual(compiled.source_sha256,
                         CompiledExpansionTemplates(iter(templates)).source_sha256)
        self.assertNotEqual(compiled.source_sha256,
                            CompiledExpansionTemplates(templates[:2]).source_sha256)

    def test_compilation_consumes_generator_only_once_across_documents(self):
        called = []
        def declarations():
            called.append("read")
            yield ExpansionTemplate("travel", "bilade", "körde bil", ("till",))
        compiled = CompiledExpansionTemplates(declarations())
        for phrase in ("Jag bilade till Europa.", "Vi bilade till Norge."):
            doc = ContextDocument.from_text(phrase)
            mention, = doc.mentions("bilade")
            decision = route_evidence(doc, mention, CANDIDATES, evidence("travel"))
            self.assertIn("körde bil", render_approved(doc, (decision,), compiled).derived)
        self.assertEqual(called, ["read"])

    def test_conflicts_abstentions_and_validation_preserved(self):
        doc = ContextDocument.from_text("Jag bilade upp golvet.")
        mention, = doc.mentions("bilade")
        decision = route_evidence(doc, mention, CANDIDATES, evidence("demolition"))
        conflicting = (
            ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
            ExpansionTemplate("demolition", "bilade", "slog sönder", ("upp",)),
        )
        self.assertEqual(render_approved(doc, (decision,), conflicting),
                         render_approved(doc, (decision,),
                                         CompiledExpansionTemplates(conflicting)))
        with self.assertRaises(ValueError):
            CompiledExpansionTemplates((ExpansionTemplate("travel", "bilade", "\n"),))
        with self.assertRaises(TypeError):
            CompiledExpansionTemplates((object(),))
        compiled = CompiledExpansionTemplates(conflicting)
        with self.assertRaises(TypeError):
            compiled.by_key[("x", "y")] = ()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            compiled.source_sha256 = "tampered"


if __name__ == "__main__":
    unittest.main()
