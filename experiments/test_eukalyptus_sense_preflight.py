"""Invented controls for beta-only exposure and strict current-source admission."""
import unittest
import xml.etree.ElementTree as ET

from .eukalyptus_sense_preflight import (
    Document, FocusExposure, exclude_documents, qualify, words, preflight,
)


def doc(text, tokens):
    s=ET.Element("s")
    for word,sense,quality in tokens:
        ET.SubElement(s,"t",word=word,sense=sense,sense_quality=quality,read_as="")
    return Document(text,(s,))


class DocumentsTests(unittest.TestCase):
    def setUp(self):
        self.one=doc("zaviku qunep.",[("zaviku","zaviku..1","4"),("qunep","other","3"),(".","","")])
        self.two=doc("wexaf zaviku.",[("wexaf","other","3"),("zaviku","zaviku..2","3"),(".","","")])
        self.clean=doc("codrem tipras.",[("codrem","codrem..1","4"),("tipras","other","3"),(".","","")])
        self.old={"a":self.one,"b":self.two,"c":self.clean}
        self.new=dict(self.old)

    def test_exact_context_maps_whole_document(self):
        focus=FocusExposure(words("zaviku qunep."),("zaviku",),"zaviku..1",True)
        selected,report=exclude_documents(self.old,self.new,[focus])
        self.assertEqual(selected,{"b","c"})
        self.assertEqual(report["direct_old_documents"],1)
        self.assertEqual(report["exact_union_matches"],1)

    def test_ambiguous_context_excludes_all_old_matches(self):
        old=dict(self.old,d=self.one)
        selected,report=exclude_documents(old,old,[
            FocusExposure(words("zaviku qunep."),("zaviku",),"zaviku..1",True)])
        self.assertEqual(selected,{"b","c"})
        self.assertEqual(report["ambiguous_exact_context_matches"],1)

    def test_changed_text_and_cross_source_exact_overlap(self):
        new=dict(self.new,b=doc("wexaf zaviku!",[("wexaf","other","3"),("zaviku","zaviku..2","3"),("!","","")]))
        selected,report=exclude_documents(self.old,new,[],additional_contexts={words("codrem tipras.")})
        self.assertEqual(selected,{"a"})
        self.assertEqual(report["unchanged_source_documents"],2)
        self.assertEqual(report["additional_context_documents"],1)

    def test_unresolved_fails_closed_even_with_unused_documents(self):
        focus=FocusExposure(("unmapped","unmapped"),("zaviku",),"zaviku..1",True)
        selected,report=exclude_documents(self.old,self.new,[focus])
        self.assertFalse(selected)
        self.assertEqual(report["unmapped_contexts"],1)

    def test_conservative_near_match_excludes_surface_and_sense_documents(self):
        phrase="zaviku "+" ".join("word"+str(i) for i in range(20))
        d=doc(phrase,[("zaviku","zaviku..1","4")]+[
            ("word"+str(i),"other","4") for i in range(20)])
        old=dict(self.old,a=d)
        # One edit, high similarity; exclude other occurrences of surface
        # even though its labels and contexts differ.
        historic=list(words(phrase))
        historic[3]="changed"
        selected,report=exclude_documents(old,old,[
            FocusExposure(tuple(historic),("zaviku",),"zaviku..1",True)])
        self.assertEqual(selected,{"c"})
        self.assertEqual(report["conservative_fallback_contexts"],1)
        self.assertEqual(report["fallback_old_documents"],2)


class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.docs={
            "one":doc("zaviku qunep.",[("zaviku","zaviku..1","4"),("qunep","q","3"),(".","","")]),
            "two":doc("wexaf zaviku.",[("wexaf","w","3"),("zaviku","zaviku..2","3"),(".","","")]),
        }
        self.inventory={"zaviku":{"zaviku..1","zaviku..2","zaviku..3"}}

    def evaluate(self,**kwargs):
        settings=dict(prior_words=set(),prior_senses=set())
        settings.update(kwargs)
        return qualify(self.docs,set(self.docs),self.inventory,**settings)

    def test_contrast_without_admission_or_scoring(self):
        r=self.evaluate()
        self.assertEqual(r["after_all_supplied_exclusions"]["contrast_occurrences"],2)
        self.assertEqual(r["after_all_supplied_exclusions"]["contrast_surfaces"],1)
        self.assertFalse(r["scored"])
        self.assertFalse(r["admitted"])

    def test_prior_any_candidate_sense_blocks_entire_surface(self):
        r=self.evaluate(prior_senses={"zaviku..3"})
        self.assertEqual(r["dispositions"]["prior_candidate_sense"],2)
        self.assertEqual(r["after_all_supplied_exclusions"]["occurrences"],0)
        self.assertEqual(self.evaluate(fn_senses={"zaviku..3"})[
            "after_all_supplied_exclusions"]["occurrences"],0)
        self.assertEqual(self.evaluate(prior_words={"zaviku"})[
            "after_all_supplied_exclusions"]["occurrences"],0)

    def test_low_quality_rejects_all_group_occurrences(self):
        self.docs["one"]=doc("zaviku zaviku.",[
            ("zaviku","zaviku..1","4"),("zaviku","zaviku..2","2"),(".","","")])
        r=self.evaluate()
        self.assertEqual(r["dispositions"]["quality_or_inventory"],2)
        self.assertEqual(r["after_all_supplied_exclusions"]["contrast_occurrences"],0)
        self.assertEqual(r["after_all_supplied_exclusions"]["occurrences"],1)

    def test_missing_source_span_fails_closed(self):
        self.docs["one"]=doc("zaviku qunep.",[("zaviku","zaviku..1","4")])
        with self.assertRaisesRegex(ValueError,"not fully aligned"):
            self.evaluate()

    def test_missing_approved_originals_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"all scoped originals"):
            preflight({},None,None,authored_words=set())


if __name__=="__main__":
    unittest.main()
