from hashlib import sha256
import json
from types import SimpleNamespace
import unittest
from experiments.compoundpiece_qualification import (
    Reference, read_reference, select_cohorts, build, score, meets_gate)


class TestCompoundPieceQualification(unittest.TestCase):
    def test_receipt_and_swedish_scope(self):
        raw = ("word,norm,segmentation,type,lang\n"
               "fiktionhus,fiktionhus,fiktion-hus,positive,sv\n"
               "fantom,fantom,fantom,negative,sv\n"
               "other,other,oth-er,positive,en\n").encode()
        receipt = json.dumps(dict(source_id="TOK-D066", original_filename="valid.csv",
                                  sha256=sha256(raw).hexdigest(), bytes_verified=len(raw),
                                  operator_use_scope="private, no training")).encode()
        rows, counts = read_reference(raw, receipt, receipt_sha256=sha256(receipt).hexdigest(),
                                      filename="valid.csv")
        assert counts == {"positive": 1, "negative": 1, "accepted_unique": 2}
        assert [r.boundaries for r in rows if r.positive] == [(7,)]
        with self.assertRaises(ValueError):
            read_reference(raw+b"x", receipt, receipt_sha256=sha256(receipt).hexdigest(),
                           filename="valid.csv")


    def test_clean_target_and_strict_component_disjointness(self):
        primary = SimpleNamespace(partition_of=lambda w: {"reserverad": "heldout",
                                                            "gammal": "development"}.get(w),
                                  report=lambda: {"partition_sha256": "fixture"})
        train = (Reference("testord", ("test", "ord"), True),
                 Reference("annat", ("annat",), False))
        val = (Reference("testord", ("test", "ord"), True),
               Reference("provord", ("prov", "ord"), True),
               Reference("nydel", ("ny", "del"), True),
               Reference("reserveradhus", ("reserverad", "hus"), True),
               Reference("gammal", ("gammal",), False))
        c = select_cohorts(train, val, exposure={"prov"}, primary=primary)
        assert c.development == (train[1],)
        assert c.validation == (val[1], val[2])
        assert c.strict == (val[2],)
        assert c.report["validation"]["positive"] == 2


    def test_paired_score_and_fail_closed_support(self):
        entries = {"fiktion": "noun", "hus": "noun", "fiktionhus": "noun",
                   "fantom": "noun"}
        base, _, _ = build(entries, "baseline")
        _, candidate, morph = build(entries, "conservative")
        report = score((Reference("fiktionhus", ("fiktion", "hus"), True),
                        Reference("fantom", ("fantom",), False)), base, candidate, morph)
        assert report["positive"] == report["negative"] == 1
        assert report["positive_gained"] - report["positive_lost"] == (
            report["candidate_positive_exact"] - report["baseline_positive_exact"])
        assert not meets_gate(report)
