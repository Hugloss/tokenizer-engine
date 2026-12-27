"""D2/D3 tests on authored fixtures only."""
import json
from pathlib import Path
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from experiments.lexicon_expansion.benchmark import run
from tokenizer_engine.lexicon_ingestion import ingest_json, ingest_tsv


class IngestionTest(unittest.TestCase):
    def test_tsv_deduplicates_and_counts(self):
        relations, report = ingest_tsv(
            "bil\tauto\tsynonym\nbil\tauto\tsynonym\nhus\tstuga\tsynonym\tland\n")
        self.assertEqual(report.rows, 3)
        self.assertEqual(report.relations, 2)
        self.assertEqual(report.duplicates_removed, 1)
        self.assertEqual(report.by_kind, (("synonym", 2),))

    def test_conflicting_kind_aborts(self):
        with self.assertRaises(ValueError):
            ingest_tsv("bil\tauto\tsynonym\nbil\tauto\tbroader\n")

    def test_malformed_scope_cannot_become_global(self):
        base = dict(source="a", target="b", kind="synonym")
        for extra in ({"context": False}, {"sense_id": 0}, {"contex": "missing"},
                      {"source": []}, {"sense_id": ""}):
            with self.assertRaises((ValueError, TypeError)):
                ingest_json(json.dumps([base | extra]))
        with self.assertRaises(ValueError):
            ingest_json('[{"source":"a","target":"b","kind":"synonym","context":"x","context":null}]')
        with self.assertRaises(ValueError):
            ingest_tsv("\ta\tb\tsynonym")

    def test_unknown_kind_rejected(self):
        with self.assertRaises(ValueError):
            ingest_tsv("bil\tauto\tlooks_like\n")

    def test_json_round_trip(self):
        relations, _ = ingest_json(json.dumps([
            {"source": "bil", "target": "auto", "kind": "synonym"},
            {"source": "hus", "target": "stuga", "kind": "synonym",
             "context": "land"}]))
        self.assertEqual(len(relations.relations), 2)
        self.assertEqual(relations.relations[1].context, "land")

    def test_selective_beats_unconditional_on_precision(self):
        results = run()
        self.assertEqual(results["selective"]["precision"], 1.0)
        self.assertEqual(results["selective"]["false_expansion_rate"], 0)
        self.assertEqual(results["unconditional"]["false_expansion_rate"], 0.5)
        self.assertEqual(results["pair_audit"]["false_expansions"], 0)
        self.assertLess(results["unconditional"]["precision"], 1.0)
        self.assertGreaterEqual(results["selective"]["recall"],
                                results["unconditional"]["recall"])

    def test_receipt_replays(self):
        path = Path(__file__).with_name("receipt_D2D3.json")
        self.assertEqual(run(), json.loads(path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
