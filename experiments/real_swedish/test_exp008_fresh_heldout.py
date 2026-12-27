"""Fresh held-out tests on fictional rows only. No gold data."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp008_fresh_heldout import FRESH_SALT, fresh_split, main, run


def row(surface, cuts):
    parts, prev = [], 0
    for cut in (*cuts, len(surface)):
        parts.append(surface[prev:cut])
        prev = cut
    return {"surface": surface, "boundaries": tuple(cuts),
            "cohort": "compound", "lexemes": tuple(parts)}


class FreshHeldoutTest(unittest.TestCase):
    def test_fresh_split_is_deterministic_and_partitioned(self):
        surfaces = [f"word{i}" for i in range(1000)]
        splits = [fresh_split(s) for s in surfaces]
        self.assertEqual(splits, [fresh_split(s) for s in surfaces])
        self.assertEqual(set(splits), {"train", "validation", "test"})
        self.assertTrue(0.17 < splits.count("test") / len(splits) < 0.23)
        self.assertNotEqual(FRESH_SALT, "EXP063-surface-v1|")

    def test_run_on_fixtures_returns_all_arms(self):
        rows = [row(f"bokhus{i}", (3,)) for i in range(60)]
        results = run(rows, exposed=set())
        self.assertNotIn("fresh_split", rows[0])
        ci = results["paired_vs_dp"]
        self.assertEqual(ci["compound_n"], results["cohorts"]["test"])
        self.assertAlmostEqual(ci["delta_macro_f1"],
                               results["supervised_v1"]["macro_boundary_f1"] -
                               results["char_lexicon_dp"]["macro_boundary_f1"])
        self.assertEqual(results["metric_gate_passed"], ci["ci95_low"] > 0)

    def test_bad_inventory_stops_before_fit(self):
        rows = [row(f"word{i}", (2,)) for i in range(60)]
        held = next(r["surface"] for r in rows if fresh_split(r["surface"]) == "test")
        with patch("exp008_fresh_heldout.fit") as fit:
            for batch, exposed in ((rows, {held}), (rows + rows[:1], set()), ([], set())):
                with self.assertRaises(ValueError):
                    run(batch, exposed=exposed)
            fit.assert_not_called()

    def test_permission_and_receipt_bound_to_exact_bytes(self):
        with TemporaryDirectory() as tmp, patch("exp008_fresh_heldout._score", return_value={}) as score:
            root = Path(tmp)
            def put(name, value):
                raw = json.dumps(value).encode()
                (root / name).write_bytes(raw)
                return hashlib.sha256(raw).hexdigest()

            source = put("original", "authored")
            receipt = put("receipt", dict(source_id="fixture", sha256=source,
                                           bytes_verified=(root / "original").stat().st_size))
            exposures = put("exposures", ["older"])
            raw = "".join(json.dumps(dict(surface="zz"+str(i), segments=[
                dict(kind="root", form=t, lexeme=t) for t in ("zz", str(i))])) + "\n"
                          for i in range(60)).encode()
            (root / "input").write_bytes(raw)
            approval = dict(scope="EXP068", approved=True, approver="fixture", date="2020-01-01",
                            original_sha256=source, source_id="fixture", receipt_sha256=receipt,
                            exposures_sha256=exposures, input_sha256=hashlib.sha256(raw).hexdigest())
            args = [v for k in ("input", "out", "original", "receipt", "exposures", "permission-record")
                    for v in ("--"+k, str(root / k))]
            def invoke(record):
                return main(args + ["--permission-sha256", put("permission-record", record)])
            for record in ({}, dict(approval, scope="EXP063"), dict(approval, approved=False),
                           dict(approval, receipt_sha256="0"*64), dict(approval, input_sha256="0"*64)):
                with self.assertRaises(ValueError):
                    invoke(record)
            score.assert_not_called()
            self.assertEqual(invoke(approval), 0)
            with self.assertRaises(FileExistsError):
                invoke(approval)
            score.assert_called_once()


if __name__ == "__main__":
    unittest.main()
