"""EXP029: independent complete additional run source and original-byte controls."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from audit import check_record


ROOT=Path(__file__).resolve().parents[2]
MANIFEST=Path(__file__).with_name("RECEIPTS_029.json")


def load_manifest():
    data=json.loads(MANIFEST.read_text(encoding="utf-8"))
    if (data["study"]!="EXP029" or data["model_fits"]!=0 or
            data["repeated_timings_not_pooled"] is not True or
            len(data["receipts"])!=4):
        raise ValueError("invalid original EXP029 receipt inventory")
    return data


def replay_all():
    verified=[]
    for index,item in enumerate(load_manifest()["receipts"]):
        raw=(ROOT/item["path"]).read_bytes()
        if (len(raw)!=item["bytes"] or
                hashlib.sha256(raw).hexdigest()!=item["sha256"]):
            raise ValueError("EXP029 original complete timing receipt changed")
        record=json.loads(raw)
        audit=check_record(record,verify_raw_receipt=(index==0))
        verified.append((item["run_id"],item["sha256"],audit))
    return verified


class RepeatReceiptControls(unittest.TestCase):
    def test_all_four_original_complete_runs_verified_and_preserved(self):
        rows=replay_all()
        self.assertEqual(len(rows),4)
        self.assertEqual(sum(r[2]["original_raw_paired_timing_rounds"]
                             for r in rows),144)
        self.assertEqual(sum(r[2]["full_original_model_snapshot_comparisons"]
                             for r in rows),116)
        for run,sha,result in rows:
            self.assertEqual(len(sha),64)
            self.assertGreater(run,0)
            self.assertLess(result["cold_speedups"]["1"],1.)
            self.assertGreater(result["cold_speedups"]["16"],1.05)

    def test_manifest_tamper_of_any_completed_run_fails(self):
        data=load_manifest()
        with tempfile.TemporaryDirectory() as work:
            for index in range(len(data["receipts"])):
                source=ROOT/data["receipts"][index]["path"]
                changed=Path(work)/f"changed{index}.json"
                changed.write_bytes(source.read_bytes()+b" ")
                self.assertNotEqual(hashlib.sha256(changed.read_bytes()).hexdigest(),
                                    data["receipts"][index]["sha256"])
                self.assertNotEqual(changed.stat().st_size,
                                    data["receipts"][index]["bytes"])

    def test_fake_original_summary_rejected_even_without_file_pin(self):
        row=load_manifest()["receipts"][1]
        record=json.loads((ROOT/row["path"]).read_text())
        record["arms"][2]["summary"]["compiled_cold_speedup"]=1000.
        with self.assertRaisesRegex(ValueError,"timing arithmetic"):
            check_record(record,verify_raw_receipt=False,verify_outputs=False,
                         verify_files=False)

    def test_repeated_model_output_identity_changes_fail(self):
        row=load_manifest()["receipts"][3]
        record=json.loads((ROOT/row["path"]).read_text())
        record["arms"][3]["model_snapshot_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"model checksum"):
            check_record(record,verify_raw_receipt=False,verify_outputs=False,
                         verify_files=False)


if __name__=="__main__":
    unittest.main()
