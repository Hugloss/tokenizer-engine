"""Narrow source-inventory compatibility: CHARREF001 + original WSD019/WSD020.

Synthetic repository trees only, no publisher data, model training, HTTP
requests or user/private source information.
"""
import json
from pathlib import Path
import tempfile
import unittest

from research_ledger import (
    inventory, primary_identity, scan_experiments, study_id_collisions,
)


def make_study(root: Path, folder: str, suffix: str) -> Path:
    p=root/"experiments"/folder
    p.mkdir(parents=True,exist_ok=True)
    (p/f"PROTOCOL_{suffix}.md").write_text("frozen original protocol\n")
    (p/f"RESULTS_{suffix}.md").write_text("source-negative result\n")
    (p/f"VERIFICATION_{suffix}.json").write_text("{}\n")
    (p/"test_audit.py").write_text("import unittest\n")
    return p


def write_review(root,folder,suffix,*,result_suffix=None):
    k="experiments/"+folder
    review=root/"docs"/"RESEARCH_REVIEW.json"
    review.parent.mkdir(exist_ok=True)
    review.write_text(json.dumps({
        "schema_version":1,
        "studies":{k:{
            "assessment":"negative_synthetic",
            "evidence":k+"/RESULTS_"+(result_suffix or suffix)+".md",
            "takeaway":"Negative control preserved without a model promotion",
            "limitation":"Synthetic records, no real source/model quality",
            "model_promoted":False,
        }},
    }),encoding="utf-8")


class FamilyCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/"experiments").mkdir()

    def test_CHARREF001_valid_source_family_and_uppercase_receipt(self):
        p=make_study(self.root,"char_ngram_reference","CHARREF001")
        (p/"RECEIPT_CHARREF001.json").write_text("{}\n")
        write_review(self.root,"char_ngram_reference","CHARREF001")
        result=inventory(self.root)
        self.assertEqual((result["study_count"],result["evidence_family_count"]),
                         (1,1))
        self.assertEqual(result["unreviewed"],())
        row,=result["records"]
        self.assertEqual(row["study_id"],"CHARREF001")
        family,=row["evidence_families"]
        self.assertEqual((family["identity"],family["role"]),
                         ("CHARREF001","primary"))
        self.assertEqual(family["receipts"],(
            "experiments/char_ngram_reference/RECEIPT_CHARREF001.json",))
        self.assertNotIn("original_receipt_not_committed",row["evidence_gaps"])
        self.assertIn("experiments/char_ngram_reference/VERIFICATION_CHARREF001.json",
                      family["verification"])

    def test_canonical_WSD020_secondary_preserves_original_WSD019_primary(self):
        p=make_study(self.root,"swewic_lexical_exposure","WSD019")
        (p/"receipt_WSD019.json").write_text("{}\n")
        (p/"PROTOCOL_WSD020.md").write_text("administrative only\n")
        (p/"RESULTS_WSD020.md").write_text("original source evidence\n")
        (p/"receipt_WSD020.json").write_text('{"original_receipt":"pin"}\n')
        (p/"VERIFICATION_WSD020.json").write_text("{}\n")
        write_review(self.root,"swewic_lexical_exposure","WSD019",
                     result_suffix="WSD020")
        result=inventory(self.root)
        self.assertEqual(result["study_count"],1)
        self.assertEqual(result["evidence_family_count"],2)
        self.assertEqual(result["unreviewed"],())
        row,=result["records"]
        self.assertEqual(row["study_id"],"WSD019")
        primary,secondary=row["evidence_families"]
        self.assertEqual((primary["identity"],primary["role"]),
                         ("WSD019","primary"))
        self.assertEqual((secondary["identity"],secondary["role"]),
                         ("WSD020","secondary_study"))
        self.assertEqual(primary["receipts"],(
            "experiments/swewic_lexical_exposure/receipt_WSD019.json",))
        self.assertEqual(secondary["receipts"],(
            "experiments/swewic_lexical_exposure/receipt_WSD020.json",))
        self.assertEqual(study_id_collisions(scan_experiments(self.root)),{})

    def test_synthetic_results_cannot_qualify_the_gold_protocol(self):
        folder = make_study(self.root, "compound_allomorphs", "064")
        (folder / "PROTOCOL_063.md").touch()
        (folder / "receipt_064_summary.json").touch()
        record, = scan_experiments(self.root)
        self.assertEqual(record.derived_status, "protocol_preflight_only")
        self.assertIsNone(record.result)
        gold, synthetic = record.evidence_families
        self.assertEqual((gold.identity, gold.receipts), ("EXP063", ()))
        self.assertEqual(synthetic.identity, "EXP064")
        self.assertIn("original_receipt_not_committed", synthetic.evidence_gaps)
        (folder / "PROTOCOL_067.md").touch()
        (folder / "RESULTS_067.md").touch()
        record, = scan_experiments(self.root)
        self.assertIsNone(record.result)
        self.assertEqual(record.derived_status, "protocol_preflight_only")
        self.assertIn("EXP067", {f.identity for f in record.evidence_families})
        (folder / "RESULTS_065.md").touch()
        with self.assertRaisesRegex(ValueError, "without matching frozen protocol"):
            scan_experiments(self.root)
        (folder / "PROTOCOL_065.md").touch()
        with self.assertRaisesRegex(ValueError, "expected EXP063"):
            scan_experiments(self.root)

    def test_other_directories_cannot_add_a_second_classic_protocol(self):
        p=make_study(self.root,"alpha","WSD019")
        (p/"receipt_WSD019.json").write_text("{}\n")
        (p/"PROTOCOL_WSD020.md").write_text("illicit second\n")
        (p/"RESULTS_WSD020.md").write_text("illicit result\n")
        with self.assertRaisesRegex(ValueError,"expected one numbered"):
            scan_experiments(self.root)

    def test_renumbering_scope_rejects_third_id_or_missing_historical(self):
        p=make_study(self.root,"swewic_lexical_exposure","WSD019")
        (p/"PROTOCOL_WSD020.md").write_text("admin\n")
        (p/"RESULTS_WSD020.md").write_text("admin\n")
        self.assertEqual(len(scan_experiments(self.root)),1)
        (p/"PROTOCOL_WSD021.md").write_text("third\n")
        with self.assertRaisesRegex(ValueError,"immutable WSD019/WSD020"):
            scan_experiments(self.root)
        (p/"PROTOCOL_WSD021.md").unlink()
        (p/"PROTOCOL_WSD019.md").unlink()
        with self.assertRaisesRegex(ValueError,"immutable WSD019/WSD020"):
            scan_experiments(self.root)

    def test_bad_CUSTOM_identifiers_and_mismatched_uppercase_receipts_rejected(self):
        for bad in ("PROTOCOL_CHARREF01.md","PROTOCOL_CHARREF0001.md",
                    "RESULTS_CHARREFX01.md","PROTOCOL_HACK001.md"):
            self.assertIsNone(primary_identity(bad,"result" if bad.startswith("RESULTS") else "protocol"))
        p=make_study(self.root,"char_ngram_reference","CHARREF001")
        (p/"RECEIPT_CHARREF001.json.bak").write_text("untrusted backup")
        (p/"RECEIPT_CHARREF002.json").write_text("wrong family")
        write_review(self.root,"char_ngram_reference","CHARREF001")
        result=inventory(self.root)
        row,=result["records"]
        self.assertIn("original_receipt_not_committed",row["evidence_gaps"])
        self.assertEqual(row["evidence_families"][0]["receipts"],())
        self.assertNotIn("experiments/char_ngram_reference/RECEIPT_CHARREF001.json.bak",
                         row["receipts"])

    def test_original_EXP_and_WSD_family_patterns_still_recognized(self):
        self.assertEqual(primary_identity("PROTOCOL_014.md","protocol"),"014")
        self.assertEqual(primary_identity("RESULTS_014.md","result"),"014")
        self.assertEqual(primary_identity("PROTOCOL_WSD014.md","protocol"),"WSD014")
        self.assertEqual(primary_identity("RESULTS_WSD014.md","result"),"WSD014")
        self.assertEqual(primary_identity("WSD001_PROTOCOL.md","protocol"),"WSD001")
        self.assertEqual(primary_identity("PROTOCOL_CHARREF001.md","protocol"),"CHARREF001")


class SwedishLedgerTests(unittest.TestCase):
    def test_suffixed_reports_and_confirmation_have_distinct_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = make_study(root, "real_swedish", "008")
            (folder / "RESULTS_008.md").rename(folder / "RESULTS_008_BASELINES.md")
            (folder / "RESULTS_008_SUPERVISED_V2.md").touch()
            (folder / "PROTOCOL_008_FRESH_HELDOUT.md").touch()
            study, = scan_experiments(root)
            families = {f.identity: f for f in study.evidence_families}
            self.assertEqual(study.result, families["EXP008"].result)
            self.assertIn("original_receipt_not_committed", study.evidence_gaps)
            self.assertTrue(families["EXP008:SUPERVISED_V2"].result.endswith("_V2.md"))
            self.assertIsNone(families["EXP068"].result)
            self.assertFalse(families["EXP068"].verification)


if __name__=="__main__":
    unittest.main()
