"""Fictional publisher-reference mechanics, no real source rows."""
import json
from types import MappingProxyType
import unittest

from .morphology_heldout import freeze_heldout, score_frozen_heldout
from .morphology_partition import propose_family_partition
from .morphology_source_cases import propose_source_cases
from .saol_citation_lexicon import CitationLexicon
from .test_morphology_source_cases import original


class HeldoutTests(unittest.TestCase):
    def setUp(self):
        self.inf = original([
            ("fikt", "fikter", "N;NOM;PL;INDF"),
            ("fikt", "fikterna", "N;NOM;PL;DEF"),
            ("fikt", "fikters", "N;GEN;PL;INDF"),
            ("fist", "fister", "N;NOM;PL;INDF"),
            ("loma", "lomar", "V;IND;SG;ACT;PRS"),
            ("expon", "exponer", "N;NOM;PL;INDF"),
        ])
        self.der = original([("fikt", "fiktig", "N", "J", "ig", "suffix")])
        self.proposal = propose_source_cases(inflections=self.inf, derivations=self.der)
        self.partition = propose_family_partition(inflections=self.inf, derivations=self.der,
                        supplemental=None, exposure_words=["expon"], seed=1, heldout_percent=99)

    def test_pair_uses_source_identity_and_excludes_exposure(self):
        a = freeze_heldout(self.partition, self.proposal, inflections=self.inf, derivations=self.der)
        self.assertEqual(a.report()["distinct_pairs"]["selected_pairs"], 1)
        self.assertEqual(a.report()["distinct_pairs"]["strata"], {"edit_one": 1})
        self.assertEqual(a.report()["counts"]["inflection"]["dispositions"]["admitted_source_reference"], 5)
        self.assertNotIn("exponer", repr(a))
        self.assertNotIn("fikter", repr(a))
        self.assertFalse(a.report()["expert_reannotation"])
        self.assertEqual(a.report(), freeze_heldout(self.partition, self.proposal, inflections=self.inf, derivations=self.der).report())

    def test_frozen_scoring_and_receipt_drift(self):
        a = freeze_heldout(self.partition, self.proposal, inflections=self.inf, derivations=self.der)
        lexicon = CitationLexicon(MappingProxyType({"fikt": "noun", "fist": "noun", "loma": "verb"}), json.dumps({"fixture": True}))
        r = score_frozen_heldout(a, expected_freeze=a.report(), citation=lexicon)
        self.assertTrue(r["heldout_scored"])
        self.assertFalse(r["promotion_authorized"])
        self.assertEqual(r["results"]["productive"]["c7"]["total"], 5)
        self.assertEqual(r["results"]["productive"]["c8"]["total"], 1)
        self.assertEqual(r["results"]["productive"]["distinct_pairs"]["total"], 1)
        self.assertEqual(r["results"]["productive"]["distinct_pair_strata"]["edit_one"]["total"], 1)
        with self.assertRaises(ValueError):
            score_frozen_heldout(a, expected_freeze=dict(a.report(), cohort_sha256="0"*64), citation=lexicon)
