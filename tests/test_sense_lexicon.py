"""WSD003: source-neutral sense graph and safe template integration controls.

The test fixture is independently AUTHORED; synonym links are test assumptions,
not verified Swedish lexicographic gold labels or release quality evidence.
"""

from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from experiments.sense_lexicon.fixture import (
    RECORDS, FORMS, LINKS, EXPANSIONS, PROVENANCE, build_toy,
)
from tokenizer_engine.sense_lexicon import (
    ReviewedExpansion, SenseLexicon, SenseRecord, SenseRelation, SurfaceForm,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, render_approved, route_evidence,
)


SENSES = (
    SenseCandidate("bila.travel", "körde bil"),
    SenseCandidate("bila.demolition", "mejslade"),
)


def votes(sense):
    return (
        EvidenceSignal(sense, "dep", "syntax", 2.2),
        EvidenceSignal(sense, "lex", "lexicon", 1.0),
    )


class LexiconTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lexicon = build_toy()

    def test_two_meanings_same_surface_and_no_implicit_choice(self):
        found = self.lexicon.lookup("bilade")
        self.assertEqual(tuple(x.sense_id for x in found),
                         ("bila.demolition", "bila.travel"))
        self.assertEqual({x.lemma for x in found}, {"bila"})
        self.assertEqual(len(self.lexicon.lookup("bilade", pos="VERB")), 2)
        self.assertEqual(self.lexicon.lookup("bilade", pos="NOUN"), ())
        self.assertEqual(self.lexicon.lookup("bilat"), ())
        with self.assertRaises(ValueError):
            self.lexicon.approved_templates("unknown", "bilade")

    def test_mouse_animal_and_device_do_not_cross_synonyms(self):
        animal, device = self.lexicon.lookup("mus")
        self.assertEqual((animal.sense_id, device.sense_id), ("mus.animal", "mus.device"))
        self.assertEqual(self.lexicon.synonyms("mus.animal"), ())
        self.assertEqual([x.lemma for x in self.lexicon.synonyms("mus.device")],
                         ["datormus"])
        broader, = self.lexicon.relations("mus.animal", kind="broader")
        self.assertEqual(broader.target_id, "gnagare.animal")
        self.assertFalse(self.lexicon.approved_templates("mus.animal", "mus"))
        self.assertEqual(self.lexicon.approved_templates("mus.device", "mus")[0].replacement,
                         "datormus")

    def test_doctor_and_derivational_links_not_synonyms(self):
        self.assertEqual([x.lemma for x in self.lexicon.synonyms("doktor.physician")],
                         ["läkare"])
        self.assertEqual(self.lexicon.synonyms("doktor.academic"), ())
        self.assertEqual(self.lexicon.relations("doktor.academic")[0].kind, "related")
        self.assertEqual(self.lexicon.synonyms("plockning.noun"), ())
        derivation, = self.lexicon.relations("plockning.noun")
        self.assertEqual(derivation.kind, "derivational")

    def test_lexicalized_name_case_distinction(self):
        self.assertEqual(self.lexicon.lookup("Tornet")[0].pos, "PROPN")
        self.assertEqual(self.lexicon.lookup("tornet")[0].pos, "NOUN")
        self.assertEqual(self.lexicon.lookup("TORNET"), ())
        self.assertEqual(self.lexicon.lookup("Tornet", pos="NOUN"), ())

    def test_transitive_synonym_closure_is_not_inferred(self):
        first, = self.lexicon.synonyms("chain.a")
        self.assertEqual(first.sense_id, "chain.b")
        second, = self.lexicon.synonyms("chain.b")
        self.assertEqual(second.sense_id, "chain.c")
        self.assertNotIn("chain.c", (s.sense_id for s in self.lexicon.synonyms("chain.a")))
        self.assertEqual(self.lexicon.approved_templates("chain.a", "alfa"), ())

    def test_two_occurrences_expanded_only_via_reviewed_templates(self):
        text = "Jag bilade upp golvet och bilade ner till Europa."
        doc = ContextDocument.from_text(text)
        one, two = doc.mentions("bilade")
        selected = (
            route_evidence(doc, one, SENSES, votes("bila.demolition")),
            route_evidence(doc, two, SENSES, votes("bila.travel")),
        )
        self.assertEqual(len(self.lexicon.lookup("bilade")), 2)
        templates = (self.lexicon.approved_templates("bila.demolition", "bilade") +
                     self.lexicon.approved_templates("bila.travel", "bilade"))
        result = render_approved(doc, selected, templates)
        self.assertEqual(result.derived,
                         "Jag mejslade upp golvet och körde bil ner till Europa.")
        self.assertEqual(result.original, text)
        self.assertEqual([r.reason for r in result.records], ["expanded", "expanded"])

    def test_reviewed_relation_not_sufficient_without_exact_construction(self):
        doc = ContextDocument.from_text("Jag bilade genom Tyskland.")
        mention, = doc.mentions("bilade")
        selected = route_evidence(doc, mention, SENSES, votes("bila.travel"))
        result = render_approved(
            doc, (selected,), self.lexicon.approved_templates("bila.travel", "bilade"))
        self.assertEqual(result.derived, doc.text)
        self.assertEqual(result.records[0].reason, "no_approved_template")

    def test_byte_exact_original_and_nul_retained(self):
        original = "Åsa bilade ner till Europa 🐎.\x00"
        doc = ContextDocument.from_text(original)
        mention, = doc.mentions("bilade")
        selected = route_evidence(doc, mention, SENSES, votes("bila.travel"))
        out = render_approved(
            doc, (selected,), self.lexicon.approved_templates("bila.travel", "bilade"))
        self.assertEqual(out.derived, "Åsa körde bil ner till Europa 🐎.\x00")
        self.assertEqual(out.original, original)
        self.assertEqual(out.records[0].old_byte_start, len("Åsa ".encode("utf-8")))
        self.assertEqual(out.derived.encode("utf-8")[
            out.records[0].new_byte_start:out.records[0].new_byte_end], "körde bil".encode("utf-8"))

    def test_conflicting_reviewed_forms_delegate_to_guarded_renderer(self):
        new_form = SurfaceForm("hackade", "mejsla.demolition")
        new_exp = ReviewedExpansion("bila.demolition", "mejsla.demolition",
                                    "bilade", "hackade", ("upp",), PROVENANCE)
        lexicon = SenseLexicon(RECORDS, (*FORMS, new_form), LINKS,
                               (*EXPANSIONS, new_exp))
        doc = ContextDocument.from_text("Jag bilade upp golvet.")
        mention, = doc.mentions("bilade")
        selected = route_evidence(doc, mention, SENSES, votes("bila.demolition"))
        out = render_approved(doc, (selected,),
                              lexicon.approved_templates("bila.demolition", "bilade"))
        self.assertEqual(out.derived, doc.text)
        self.assertEqual(out.records[0].reason, "conflicting_templates")

    def test_source_order_independent_fingerprint_and_indexes(self):
        lexicon = SenseLexicon(RECORDS[::-1], FORMS[::-1], LINKS[::-1],
                               EXPANSIONS[::-1])
        self.assertEqual(self.lexicon.source_sha256, lexicon.source_sha256)
        self.assertEqual(self.lexicon.lookup("bilade"), lexicon.lookup("bilade"))
        self.assertEqual(self.lexicon.inventory.senses, len(RECORDS))
        self.assertEqual(self.lexicon.inventory.synonym_edges, 6)
        self.assertEqual(self.lexicon.inventory.reviewed_expansions, len(EXPANSIONS))
        self.assertEqual(len(self.lexicon.source_sha256), 64)

    def test_read_only_indexes_and_source_identity(self):
        with self.assertRaises(TypeError):
            self.lexicon.surface_index["bilade"] = ()
        with self.assertRaises(TypeError):
            self.lexicon.sense_index["bad"] = RECORDS[0]
        with self.assertRaises((AttributeError, TypeError)):
            self.lexicon.source_sha256 = "arbitrary replacement"

    def test_repeat_lookup_does_not_repeat_manifest_generation(self):
        # Derived lookup information is shared and exposed rather than hidden.
        with patch("tokenizer_engine.sense_lexicon.json.dumps",
                   side_effect=AssertionError("index was rebuilt")):
            for _ in range(500):
                self.assertEqual(len(self.lexicon.lookup("bilade")), 2)
                self.assertEqual(len(self.lexicon.relations("bila.travel")), 1)

    def test_reject_duplicate_and_unresolved_references(self):
        bad_inputs = (
            (RECORDS + (RECORDS[0],), FORMS, LINKS, EXPANSIONS),
            (RECORDS, FORMS + (FORMS[0],), LINKS, EXPANSIONS),
            (RECORDS, FORMS + (SurfaceForm("x", "nonexistent"),), LINKS, EXPANSIONS),
            (RECORDS, FORMS, LINKS + (LINKS[0],), EXPANSIONS),
            (RECORDS, FORMS, LINKS + (
                SenseRelation("bila.travel", "none", "synonym", PROVENANCE),), EXPANSIONS),
            (RECORDS, FORMS, LINKS + (
                SenseRelation("bila.travel", "bila.travel", "synonym", PROVENANCE),), EXPANSIONS),
            (RECORDS, FORMS, LINKS + (
                SenseRelation("bila.travel", "mus.animal", "synonym", PROVENANCE),), EXPANSIONS),
            (RECORDS, FORMS, LINKS + (
                SenseRelation("bila.travel", "kora_bil.travel", "unknown", PROVENANCE),), EXPANSIONS),
        )
        for params in bad_inputs:
            with self.subTest(case=str(params[-2])[-100:]):
                with self.assertRaises((ValueError, TypeError)):
                    SenseLexicon(*params)

    def test_reject_invalid_surface_or_unattested_inflection(self):
        for invalid in (
            ReviewedExpansion("bila.travel", "kora_bil.travel", "bilat",
                              "körde bil", ("ner", "till"), PROVENANCE),
            ReviewedExpansion("bila.travel", "kora_bil.travel", "bilade",
                              "flög", ("ner", "till"), PROVENANCE),
            ReviewedExpansion("bila.travel", "mus.device", "bilade",
                              "datormus", (), PROVENANCE),
            ReviewedExpansion("bila.travel", "kora_bil.travel", "bilade",
                              "körde bil", ("ner till",), PROVENANCE),
        ):
            with self.subTest(representation=invalid):
                with self.assertRaises(ValueError):
                    SenseLexicon(RECORDS, FORMS, LINKS, (*EXPANSIONS, invalid))

    def test_reject_malformed_unicode_and_expansion_text(self):
        with self.assertRaises(ValueError):
            SenseLexicon((*RECORDS, SenseRecord("bad", "\ud800", "VERB",
                                                "bad", PROVENANCE)), FORMS, LINKS, EXPANSIONS)
        with self.assertRaises(ValueError):
            SenseLexicon(RECORDS, FORMS, LINKS, (*EXPANSIONS,
                         ReviewedExpansion("bila.travel", "kora_bil.travel",
                                           "bilade", "körde\nbil", (), PROVENANCE)))

    def test_unknown_sense_and_relation_kind_fail_closed(self):
        with self.assertRaises(ValueError):
            self.lexicon.relations("not_known")
        with self.assertRaises(ValueError):
            self.lexicon.relations("bila.travel", kind="equivalent_but_unknown")
