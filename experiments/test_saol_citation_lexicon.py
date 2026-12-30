"""Fictional JSONL and source proposals; no publisher data."""
import json
from hashlib import sha256
import unittest

from .saol_citation_lexicon import project_citation_lexicon
from .morphology_development import DerivationVeto, prepare_development, development_report
from .test_morphology_source_cases import original
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer


def make_receipt(raw, **changes):
    receipt = {"schema_version": 1, "record_type": "CALLER_PINNED_BYTES_ONLY",
               "source_id": "TOK-D091", "original_filename": "saol14-faksimil.jsonl",
               "operator_use_scope": "C7/C8 local private noncommercial citation lexicon; aggregates only",
               "permission_evidence_ref": "Fictional fixture",
               "bytes_verified": len(raw), "sha256": sha256(raw).hexdigest(),
               **dict.fromkeys(("bytes_in_git", "training_authorized", "rights_independently_authenticated",
                                "catalog_independently_attested", "point_in_time_verified"), False)}
    receipt.update(changes)
    data = json.dumps(receipt).encode()
    return dict(receipt_bytes=data, receipt_sha256=sha256(data).hexdigest())


def make_raw(rows):
    return b"".join((json.dumps({"normaliserat_ord": word, "upos": pos,
                                 "unused_answers": unused}, ensure_ascii=False) + "\n").encode()
                    for word, pos, unused in rows)


class CitationTests(unittest.TestCase):
    def test_select_fields_and_refuse_aliases_and_pos_conflicts(self):
        rows = [("fikt", "NOUN", "unused"), ("fikt", "NOUN", "different"),
                ("loma", "VERB", None), ("Loma", "VERB", None),
                ("duma", "VERB", None), ("duma", "X", None),
                ("dumi", "PRON", None), ("multi word", "NOUN", None),
                ("snabb", "ADJ", None)]
        raw = make_raw(rows)
        got = project_citation_lexicon(raw, **make_receipt(raw))
        self.assertEqual(dict(got.entries), {"fikt": "noun", "snabb": "adjective"})
        report = got.report()
        self.assertEqual(report["counts"]["physical_rows"], 9)
        self.assertEqual(report["counts"]["alias_rows"], 2)
        self.assertEqual(report["counts"]["pos_conflict_rows"], 2)
        self.assertNotIn("fikt", repr(got))
        self.assertNotIn("fikt", json.dumps(report))
        other = make_raw([(word, pos, {"changed": True}) for word, pos, _ in rows])
        self.assertEqual(got.entries, project_citation_lexicon(other, **make_receipt(other)).entries)

    def test_refuse_drift_schema_and_widened_permissions(self):
        raw = make_raw([("fikt", "NOUN", None)])
        for updates in ({"training_authorized": True}, {"operator_use_scope": "training"},
                        {"source_id": "TOK-D096"}, {"bytes_verified": 7}, {"sha256": "0"*64}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                project_citation_lexicon(raw, **make_receipt(raw, **updates))
        with self.assertRaises(ValueError):
            project_citation_lexicon(raw + b"\n", **make_receipt(raw))
        for bad in (b'{"normaliserat_ord":"fikt","upos":"NOUN","upos":"VERB"}\n',
                    b'{"normaliserat_ord":"fikt","upos":5}\n',
                    b'{"normaliserat_ord":"fikt","upos":"NOUN","x":NaN}\n'):
            with self.assertRaises(ValueError):
                project_citation_lexicon(bad, **make_receipt(bad))

    def test_derivation_veto_requires_unique_relation_and_exact_round_trip(self):
        analyzer = MorphologyAnalyzer({"fikt": "noun"})
        baseline = CompoundTokenizer({"fikt": 10, "lös": 10})
        guard = DerivationVeto(baseline, analyzer)
        self.assertTrue(baseline.analyze("fiktlös")[0].is_compound)
        result = guard.analyze("fiktlös")[0]
        self.assertEqual(result.status, "unknown")
        self.assertTrue(result.verify_round_trip())
        self.assertEqual(guard.analyze("fikt"), baseline.analyze("fikt"))
        self.assertEqual(DerivationVeto(baseline, MorphologyAnalyzer(
            {"fikt": "noun", "fiktlös": "adjective"})).analyze("fiktlös"),
            baseline.analyze("fiktlös"))

    def test_development_only_report_and_missing_control_not_zero(self):
        inf = original([(f"fikt{i}", f"fikt{i}er", "N;NOM;PL;INDF") for i in range(20)])
        der = original([(f"loma{i}", f"loma{i}ig", "N", "ADJ", "ig", "suffix") for i in range(20)])
        raw = make_raw([(f"fikt{i}", "NOUN", None) for i in range(20)]
                       + [(f"loma{i}", "NOUN", None) for i in range(20)] + [("ig", "NOUN", None)])
        citation = project_citation_lexicon(raw, **make_receipt(raw))
        partition, proposal = prepare_development(inflections=inf, derivations=der,
                                                  exposure_words=("fikt0",))
        result = development_report(partition=partition, proposal=proposal, citation=citation)
        self.assertFalse(result["heldout_scored"])
        self.assertFalse(result["exposure_inventory_complete"])
        self.assertIsNone(result["distinct_pairs"]["error_rate"])
        for task, kind in (("c7", "inflection"), ("c8", "derivation")):
            self.assertEqual(result[task]["total"], len(proposal.proposed_cases(
                partition, arm="development", kind=kind)))
        self.assertGreater(result["c7"]["total"], 0)
        self.assertGreater(result["c8"]["total"], 0)
        candidate = development_report(partition=partition, proposal=proposal, citation=citation,
                                       task_queries=True)
        self.assertEqual(candidate["partition"], result["partition"])
        self.assertTrue(candidate["protocol"]["task_queries"])
        self.assertFalse(candidate["heldout_scored"])
        self.assertEqual(candidate["c7"]["total"], result["c7"]["total"])
        self.assertEqual(candidate["c8"]["total"], result["c8"]["total"])
        self.assertEqual(candidate["distinct_pairs"], result["distinct_pairs"])
        self.assertEqual(candidate["derivation_splits"]["introduced"], 0)
