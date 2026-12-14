"""EXP049 negative projected-source evidence audit, with original source pins.

The original timed candidate lived temporarily at
src/tokenizer_engine/projected_source_pair.py on original exact checkout.
After its gate failed, it was moved into experiments/ as a *historical*
research-only candidate. Never compare the original receipt to current
source file bytes or rewrite original benchmark timings.
"""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference


HERE=Path(__file__).resolve().parent
ORIGINAL_RUN=49388850402
ORIGINAL_CHECKOUT="8efa69aea54a2570be76943e33a3e825ea11bbb1"
ORIGINAL_JOBS=frozenset((152007198678,152007199123))
SOURCE_PINS={
    "experiments/compact_source_pair/benchmark.py":
        "03cf059c8aa49991cfa2a0ec6d5c9d6ad031ec62f017798b4fa6e075ca5e6b6c",
    "experiments/projected_source_pair/benchmark.py":
        "ee06a1fe917d4c4dcbb64a6a9d2c1bc603fef02b86fcddd46e51df370a1e8c0b",
    "src/tokenizer_engine/compact_context.py":
        "d688b6f61fca0970dcd120ead06bf60b60f6bb9f0de2710c078d61bfbe313271",
    "src/tokenizer_engine/compact_source_pair.py":
        "b2542e433845cf284bcf155f1ad27538e298be532542aba183cbb0f8f02bc5a1",
    "src/tokenizer_engine/projected_source_pair.py":
        "647a439a74ef3a77f6b6203db73eebc7c1b573b9f388bfff97042484d9cd5c50",
}
FIXTURE_SHA256="8d9d0dbe02b65f85a1ac07c23ba031fa66fb83f2445693da0636078054ca6c77"
SOURCE_A="94f67d90873ae0fca3fb10471bbcaa24d5322c90498d2431062d667e8edff195"
SOURCE_B="798650119879864779dff04aea6201e8c37903513350e379c90d04168e165a17"
RAW_SHA={
    "0":"43da9974b5b84bd65c807425cc035cea55bd3ad0751ec411aa0f1cd1cc88c349",
    "123":"cd3c27b9959442f1b64ade8b6032eb2b3e576eb39fe351d5696ce6ae48891b61",
}
COHORTS={
    "no_loss":{
        "left_missing_total":0,"left_shared_missing_total":0,
        "right_missing_total":0,"right_shared_missing_total":0,
        "parity_vectors":512,
        "parity_sha256":"d1c74015c55240e15e926708c15ce8b396c5e1ef8fd2977d597a940cece45044",
    },
    "shared_loss":{
        "left_missing_total":128,"left_shared_missing_total":128,
        "right_missing_total":128,"right_shared_missing_total":128,
        "parity_vectors":512,
        "parity_sha256":"4d9ecd5c2aefcf887b2146662ffbc4544d4e5f7771fc098d76d7a68b7738e0d7",
    },
    "unique_loss":{
        "left_missing_total":64,"left_shared_missing_total":0,
        "right_missing_total":64,"right_shared_missing_total":0,
        "parity_vectors":512,
        "parity_sha256":"6fae4d88069ce9145e11025efc9c59ad938ac2d22202b4ddd4ff1b867541dc89",
    },
}
FAMILIES=("unique_loss","shared_loss","no_loss")
SCENARIOS=("warm_256","cold_256","cold_one")
ROWS=frozenset(f"{family}:{scenario}" for family in FAMILIES for scenario in SCENARIOS)
ARMS=frozenset(("original","projected"))


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def audit_one(receipt):
    if type(receipt) is not dict or receipt.get("study")!="EXP049":
        raise ValueError("study identity changed")
    if receipt.get("checkout")!=ORIGINAL_CHECKOUT:
        raise ValueError("original exact source checkout changed")
    if receipt.get("files_sha256")!=SOURCE_PINS:
        raise ValueError("original archived source-byte pins changed")
    if (receipt.get("protocol"),receipt.get("python"))!=(1,"3.11.18"):
        raise ValueError("protocol/Python version changed")
    seed=receipt.get("hashseed")
    if seed not in ("0","123"):
        raise ValueError("unexpected hash seed")
    cpu=receipt.get("cpus")
    if (type(cpu) is not list or len(cpu)!=2 or
            not all(type(x) is int and x>=0 for x in cpu)
            or len(set(cpu))!=2):
        raise ValueError("strict two-CPU affinity not proven")
    if (receipt.get("clause_count"),receipt.get("mentions_per_source"),
            receipt.get("pairs"),receipt.get("source_vocab_left"),
            receipt.get("source_vocab_right"),receipt.get("common_vocab_types"),
            receipt.get("original_raw_observations"))!=(
        768,128,256,1539,1538,769,162
    ):
        raise ValueError("frozen original cohort/control dimensions changed")
    if (receipt.get("fixture_sha256"),receipt.get("source_a_sha256"),
        receipt.get("source_b_sha256"))!=(FIXTURE_SHA256,SOURCE_A,SOURCE_B):
        raise ValueError("fixture/source identity changed")
    if receipt.get("families")!=list(FAMILIES) or receipt.get("scenarios")!=list(SCENARIOS):
        raise ValueError("workload order/identity changed")
    if receipt.get("cohorts")!=COHORTS:
        raise ValueError("full nine-feature parity or focus exclusions modified")
    timings=receipt.get("timings")
    if type(timings) is not dict or set(timings)!=ROWS:
        raise ValueError("one or more originally timed workloads missing")
    raw={}
    ratios={}
    for name,row in timings.items():
        if type(row) is not dict or set(row)!={"raw_ns","median_ns","original_over_projected"}:
            raise ValueError("timing row summary has changed")
        times=row["raw_ns"]
        if type(times) is not dict or set(times)!=ARMS:
            raise ValueError("timing arm omitted")
        for arm in ARMS:
            originals=times[arm]
            if (type(originals) is not list or len(originals)!=9 or
                    any(type(x) is not int or x<=0 for x in originals)):
                raise ValueError("original raw timing pair changed")
        medians={arm:statistics.median(originals) for arm,originals in times.items()}
        if medians!=row["median_ns"]:
            raise ValueError("median does not match preserved original times")
        ratio=medians["original"]/medians["projected"]
        if row["original_over_projected"]!=ratio:
            raise ValueError("reported speedup is inconsistent")
        raw[name]=times
        ratios[name]=ratio
    if receipt.get("raw_timing_sha256")!=RAW_SHA[seed] or digest(raw)!=RAW_SHA[seed]:
        raise ValueError("original 162 raw observations altered")
    for family in FAMILIES:
        if ratios[f"{family}:cold_256"]>=1.05:
            raise ValueError("a failed cold admission case was omitted")
        if ratios[f"{family}:cold_one"]>=1:
            raise ValueError("a cold one-off regression was omitted")
        if ratios[f"{family}:warm_256"]>=1.05:
            raise ValueError("an unsupported warm improvement was claimed")
    return ratios


def audit_bundle(bundle):
    if (type(bundle) is not dict or bundle.get("study")!="EXP049"
            or bundle.get("kind")!="preregistered-exact-checkout-negative"
            or bundle.get("run_id")!=ORIGINAL_RUN
            or bundle.get("checkout")!=ORIGINAL_CHECKOUT):
        raise ValueError("original complete GitHub checkout wrapper missing")
    rows=bundle.get("receipts")
    if type(rows) is not list or len(rows)!=2:
        raise ValueError("both original seeded results mandatory")
    if frozenset(row.get("job_id") for row in rows)!=ORIGINAL_JOBS:
        raise ValueError("original complete job identities changed")
    if set(row.get("receipt",{}).get("hashseed") for row in rows)!={"0","123"}:
        raise ValueError("both original seeded cohort results mandatory")
    results={row["receipt"]["hashseed"]:audit_one(row["receipt"]) for row in rows}
    return results


def audit_original():
    return audit_bundle(json.loads((HERE/"RECEIPTS_049.json").read_text()))


class NegativeProjectionReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads((HERE/"RECEIPTS_049.json").read_text())

    def test_exact_both_source_pinned_seeded_negative_receipts(self):
        result=audit_original()
        self.assertEqual(set(result),{"0","123"})
        self.assertEqual(len(result["0"]),9)

    def test_mutated_original_raw_time_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["timings"]["shared_loss:cold_256"]["raw_ns"]["projected"][0]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_changed_median_ratio_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["timings"]["unique_loss:cold_one"]["median_ns"]["projected"]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_fixture_and_original_commit_pins_rejected(self):
        for key in ("files_sha256","fixture_sha256","checkout",
                    "source_a_sha256","source_b_sha256"):
            x=copy.deepcopy(self.original)
            x["receipts"][0]["receipt"][key]="tampered"
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_arm_timing_and_cohort_rejected(self):
        x=copy.deepcopy(self.original)
        del x["receipts"][0]["receipt"]["timings"]["no_loss:cold_one"]
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["timings"]["no_loss:cold_one"]["raw_ns"]["projected"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["cohorts"]["shared_loss"]["parity_vectors"]=511
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_reject_changed_seed_cpu_count_and_python(self):
        for key,val in (("hashseed","44"),("cpus",[0]),
                        ("python","different")):
            x=copy.deepcopy(self.original)
            x["receipts"][0]["receipt"][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_original_seed_and_job_ids_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][0]["job_id"]=0
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_preregistered_negative_cold_gate_not_relaxed(self):
        actual=audit_original()
        self.assertTrue(all(actual[seed][f"{family}:cold_256"]<1.05
                            for seed in ("0","123") for family in FAMILIES))
        self.assertTrue(all(actual[seed][f"{family}:cold_one"]<1
                            for seed in ("0","123") for family in FAMILIES))

    def test_count_arithmetic_original_unchanged(self):
        self.assertEqual(len(ROWS),9)
        self.assertEqual(2*len(ROWS)*9*len(ARMS),324)
        self.assertEqual(9*len(ARMS)*len(ROWS),162)


if __name__=="__main__":
    unittest.main()
