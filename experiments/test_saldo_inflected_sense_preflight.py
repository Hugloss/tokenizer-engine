"""Authored-only unit cases; no publisher material or inferred gold."""
from io import BytesIO
import unittest
from xml.sax.saxutils import quoteattr

from .saldo_inflected_sense_preflight import (
    semantic_index, morphology_inventory, example_records,
    example_qualification, verify_morph_original, preflight,
)


def resource(*entries):
    return ("<LexicalResource>"+"".join(entries)+"</LexicalResource>").encode()


def feat(name, value):
    return f"<feat att={quoteattr(name)} val={quoteattr(value)}/>"


def entry(lemma, lg, sense=None, forms=()):
    return ("<LexicalEntry><Lemma><FormRepresentation>"
            +feat("writtenForm",lemma)+feat("lemgram",lg)
            +"</FormRepresentation></Lemma>"
            + "".join("<WordForm>"+feat("writtenForm",f)+"</WordForm>" for f in forms)
            + (f"<Sense id={quoteattr(sense)}/>" if sense else "")
            +"</LexicalEntry>")


def example_entry(sid,*texts):
    return ("<LexicalEntry><Lemma/><Sense id="+quoteattr(sid)+">"
            +"".join("<SenseExample>"+feat("text",t)+"</SenseExample>" for t in texts)
            +"</Sense></LexicalEntry>")


class SaldoInflectedTest(unittest.TestCase):
    def setUp(self):
        self.targets={"zaviku","zaviker"}
        self.semantic, self.semantic_report=semantic_index(resource(
            entry("zaviku","zaviku..nn.1","zaviku..1"),
            entry("zaviku","zaviku..nn.1","zaviku..2"),
            entry("vefuko","vefuko..nn.1","vefuko..1")),
            self.targets,expected_entries=3)

    def test_exact_lemgram_union(self):
        result,report=morphology_inventory(BytesIO(resource(
            entry("zaviku","zaviku..nn.1",forms=("zaviker",)),
            entry("vefuko","vefuko..nn.1",forms=("zaviker",)))),
            self.semantic,self.targets,expected_entries=2)
        self.assertEqual(self.semantic_report["multi_sense_lemgrams"],1)
        self.assertEqual(result["zaviku"],{"zaviku..1","zaviku..2"})
        self.assertEqual(result["zaviker"],{"zaviku..1","zaviku..2","vefuko..1"})
        self.assertEqual(report["queried_ambiguous_surfaces"],2)

    def test_incomplete_candidate_not_silently_removed(self):
        result,report=morphology_inventory(BytesIO(resource(
            entry("zaviku","zaviku..nn.1",forms=("zaviker",)),
            entry("tivako","tivako..nn.1",forms=("zaviker",)))),
            self.semantic,self.targets,expected_entries=2)
        self.assertNotIn("zaviker",result)
        self.assertEqual(report["queried_incomplete_surfaces"],1)

    def test_duplicate_morph_lemgram_rejected(self):
        raw=resource(entry("zaviku","zaviku..nn.1"),
                     entry("zaviku","zaviku..nn.1"))
        with self.assertRaisesRegex(ValueError,"duplicate morphology"):
            morphology_inventory(BytesIO(raw),self.semantic,self.targets,expected_entries=2)

    def test_alignment_and_duplicate_including_ineligible_record(self):
        rows,counts,report=example_records(resource(
            example_entry("zaviku..1","[zaviku] rolum","zaviku rolum",
                          "zaviku [zaviku]","[zaviku rolum]","x[zaviku]"),
            example_entry("zaviku..2","[zaviker] vefum")),expected_entries=2,expected_examples=6)
        self.assertEqual(report["aligned_marker"],2)
        self.assertEqual(report["not_single_marker"],1)
        self.assertEqual(report["nonalpha_marker"],1)
        self.assertEqual(report["not_unique_aligned_target"],2)
        result=example_qualification(rows,counts,
            {k:{"zaviku..1","zaviku..2"} for k in self.targets},
            prior_contexts=set(),prior_words=set(),prior_senses=set(),
            fn_surfaces=set(),fn_senses=set(),alias_surfaces=set())
        self.assertEqual(result["dispositions"],{"duplicate_context":1,"remaining_released_record_only":1})
        self.assertFalse(result["admitted"])
        self.assertFalse(result["scored"])

    def test_exposed_non_gold_candidate_excludes_record(self):
        rows,counts,_=example_records(resource(example_entry("zaviku..1","[zaviku] rolum")),
            expected_entries=1,expected_examples=1)
        inv={"zaviku":{"zaviku..1","zaviku..2"}}
        args=dict(prior_contexts=set(),prior_words=set(),prior_senses={"zaviku..2"},
                  fn_surfaces=set(),fn_senses=set(),alias_surfaces=set())
        r=example_qualification(rows,counts,inv,**args)
        self.assertEqual(r["dispositions"],{"prior_surface_or_candidate":1})
        args.update(prior_senses=set(),alias_surfaces={"zaviku"})
        r=example_qualification(rows,counts,inv,**args)
        self.assertEqual(r["dispositions"],{"candidate_alias_overlap":1})

    def test_contrasts_alone_cannot_admit_document_cohort(self):
        rows,counts,_=example_records(resource(
            example_entry("zaviku..1","[zaviku] rolum"),
            example_entry("zaviku..2","[zaviku] vefum")),
            expected_entries=2,expected_examples=2)
        result=example_qualification(rows,counts,{"zaviku":{"zaviku..1","zaviku..2"}},
            prior_contexts=set(),prior_words=set(),prior_senses=set(),
            fn_surfaces=set(),fn_senses=set(),alias_surfaces=set())
        self.assertEqual(result["contrast_occurrences"],2)
        self.assertFalse(result["original_document_identity_available"])
        self.assertFalse(result["admitted"])
        self.assertFalse(result["scored"])

    def test_unknown_example_metadata_fails_closed(self):
        raw=resource('<LexicalEntry><Sense id="x"><SenseExample id="y">'
                     '<feat att="text" val="[zaviku]"/></SenseExample></Sense></LexicalEntry>')
        with self.assertRaisesRegex(ValueError,"structure requires"):
            example_records(raw,expected_entries=1,expected_examples=1)

    def test_missing_original_or_invalid_receipt_fails_before_parse(self):
        with self.assertRaisesRegex(ValueError,"originals required"):
            preflight({},None,None,None,None,authored_words=set())
        with self.assertRaisesRegex(ValueError,"pinned streamed receipt"):
            verify_morph_original(BytesIO(b"authored"),b"{}","invalid")
