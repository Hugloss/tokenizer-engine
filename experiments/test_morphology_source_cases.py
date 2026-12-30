"""Author-created mapping fixtures; no real source or model access."""
import unittest
from hashlib import sha256
from .morphology_source_preflight import Original
from .morphology_partition import propose_family_partition
from .morphology_source_cases import propose_source_cases


def original(rows):
    raw = ("\n".join("\t".join(row) for row in rows) + "\n").encode()
    return Original(raw, sha256(raw).hexdigest())


class SourceCaseTests(unittest.TestCase):
    def setUp(self):
        self.inf = original([
            ("fikt", "fikter", "N;NOM;PL;INDF"),
            ("fikt", "fikter", "N;GEN;PL;INDF"),
            ("fikt", "fikter", "N;NOM;PL;INDF"),
            ("loma", "lomar", "V;IND;SG;ACT;PRS"),
            ("loma", "lomar", "V;IND;PL;ACT;PRS"),
            ("loma", "lomat", "V;V.CVB;ACT"),
            ("fikt", "fikt", "N;NOM;SG;INDF"),
            ("dumi", "dumar", "N;NOM;PL;INDF"),
            ("duma", "dumar", "V;IND;SG;ACT;PRS"),
            ("bexa", "bexor", "N;NOM;PL;INDF"),
            ("bexa", "Bexor", "N;NOM;PL;INDF"),
            ("fral", "fral", "N;NOM;SG;INDF"),
            ("frala", "fral", "N;NOM;PL;INDF"),
            ("snik", "snikare", "ADJ;CMPR;PL;INDF"),
            ("brev", "breve", "ADJ;POS;MASC;SG;DEF"),
            ("vem", "vemar", "N;NOM;PL;INDF;UNKNOWN"),
        ])
        self.der = original([
            ("fikt", "fiktal", "N", "J", "al", "suffix"),
            ("fikt", "omfikt", "N", "N", "om", "prefix"),
            ("duma", "dumor", "V", "N", "or", "suffix"),
            ("dumi", "dumor", "N", "N", "or", "suffix"),
            ("lem", "lemt", "N", "N", "t", "suffix"),
            ("lem", "lemt", "N", "N", "om", "prefix"),
            ("loma", "loma", "V", "N", "a", "suffix"),
            ("snik", "snikx", "J", "N", "q", "suffix"),
        ])

    def test_denominators_and_ambiguity(self):
        p = propose_source_cases(inflections=self.inf, derivations=self.der)
        report = p.report()
        self.assertFalse(report["scoring_performed"])
        self.assertFalse(report["holdout_verified"])
        self.assertEqual(report["inflection"]["surfaces_by_disposition"], {
            "citation_identity": 1, "proposed": 4, "surface_alias": 1,
            "unresolved_readings": 2, "unsupported_bundle": 2})
        self.assertEqual(report["derivation"]["surfaces_by_disposition"], {
            "identity_edge": 1, "prefix_out_of_scope": 1, "proposed": 2,
            "unresolved_readings": 2})
        for kind in ("inflection", "derivation"):
            source = report[kind]
            self.assertEqual(sum(source["rows_by_surface_disposition"].values()), source["physical_rows"])
            self.assertEqual(sum(source["surfaces_by_disposition"].values()), source["normalized_surfaces"])
        self.assertEqual(report["inflection"]["projected_equivalent_unique_rows_collapsed"], 2)

    def test_private_partition_handoff_and_reject_wrong_source(self):
        p = propose_source_cases(inflections=self.inf, derivations=self.der)
        split = propose_family_partition(inflections=self.inf, derivations=self.der,
                    supplemental=None, exposure_words=["fikt"], seed=1, heldout_percent=50)
        cases = []
        for arm in ("development", "heldout"):
            cases += p.proposed_cases(split, arm=arm, kind="inflection")
        self.assertEqual({c.surface for c in cases}, {"lomar", "snikare", "breve"})
        self.assertEqual(next(c for c in cases if c.surface == "lomar").features,
                         (("tense", "present"),))
        all_der = []
        for arm in ("development", "heldout"):
            all_der += p.proposed_cases(split, arm=arm, kind="derivation")
        self.assertEqual([(c.surface, c.features) for c in all_der],
                         [("snikx", (("derivational_suffix", "q"),))])
        for bad in (None, {}, "heldout"):
            with self.assertRaises(ValueError):
                p.proposed_cases(bad, arm="heldout", kind="derivation")
        different = propose_family_partition(inflections=self.inf,
            derivations=original([("z", "zq", "N", "J", "q", "suffix")]),
            supplemental=None, exposure_words=[], seed=1, heldout_percent=50)
        with self.assertRaisesRegex(ValueError, "source pins"):
            p.proposed_cases(different, arm="heldout", kind="derivation")

    def test_source_pins_and_data_private(self):
        p = propose_source_cases(inflections=self.inf, derivations=self.der)
        self.assertNotIn("fikter", repr(p))
        self.assertNotIn("fikter", str(p.report()))
        report = p.report()
        report["inflection"]["physical_rows"] = 0
        self.assertEqual(p.report()["inflection"]["physical_rows"], 16)
        with self.assertRaises(ValueError):
            propose_source_cases(inflections=Original(self.inf.raw, "0"*64),
                                 derivations=self.der)
