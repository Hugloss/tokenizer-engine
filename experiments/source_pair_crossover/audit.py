"""EXP048 original source-pair crossover receipt auditor and corruption tests.

No posthoc omission of a small input or an unsuccessful N=1/2 trial.
All 972 original timings, fixture identities and source hashes are pinned.
"""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference


HERE=Path(__file__).resolve().parent
ORIGINAL_RUN=49386880442
ORIGINAL_CHECKOUT="6b8e77bbfcae7720b7164d59b63c5c62a6baad18"
ORIGINAL_JOBS=frozenset((152000210625,152000211312))
RAW_DIGEST={
    "0":"1323c822a3f7a8e60f71e2162ca828cf779a3a982a3d25f20de2cc4b89b1bebf",
    "123":"03185208051fd2732f253675792fc96b78195de5e8931f980b615795bfdb088a",
}
SOURCE_HASHES={
    "experiments/compact_source_pair/benchmark.py":
        "03cf059c8aa49991cfa2a0ec6d5c9d6ad031ec62f017798b4fa6e075ca5e6b6c",
    "experiments/source_pair_crossover/benchmark.py":
        "521ef8c67d33591d8f119ef0eebb2ac8266715f467489cf899a51a0b49c2712f",
    "src/tokenizer_engine/compact_context.py":
        "d688b6f61fca0970dcd120ead06bf60b60f6bb9f0de2710c078d61bfbe313271",
    "src/tokenizer_engine/compact_source_pair.py":
        "b2542e433845cf284bcf155f1ad27538e298be532542aba183cbb0f8f02bc5a1",
}
FAMILIES=("large_overlap","large_disjoint","small_overlap")
REPEATS=(1,2,4,8,16,32,64,128,256)
EXPECTED_CASES={
    "large_overlap":{
        "left_source_sha256":"94f67d90873ae0fca3fb10471bbcaa24d5322c90498d2431062d667e8edff195",
        "right_source_sha256":"798650119879864779dff04aea6201e8c37903513350e379c90d04168e165a17",
        "left_type_count":1539,"right_type_count":1538,
        "shared_type_count":769,"mention_count":128,
        "parity_vectors":512,
        "pair_schedule_sha256":"1496bfcc46d2a32973e4fff4256379cf42f68052390c18e26a52dc79caf06fc9",
        "parity_sha256":"83e06c468dcf23bbe1c46e3807ab0d492be93d5a9b80ca5b319256571b868dd6",
    },
    "large_disjoint":{
        "left_source_sha256":"94f67d90873ae0fca3fb10471bbcaa24d5322c90498d2431062d667e8edff195",
        "right_source_sha256":"01b80ef61294b40a787f83a8ddd2e195abe8c506c537647d279b62277e8cfec7",
        "left_type_count":1539,"right_type_count":1538,
        "shared_type_count":1,"mention_count":128,
        "parity_vectors":512,
        "pair_schedule_sha256":"1496bfcc46d2a32973e4fff4256379cf42f68052390c18e26a52dc79caf06fc9",
        "parity_sha256":"0d9e18326ab92942cc10981b396fa16449c2fc3b37494d7e2ebfd5baf1d45381",
    },
    "small_overlap":{
        "left_source_sha256":"3a3de0fb097b605bb42ad7e1c93495a91473eb0a53273b314924010e42b02125",
        "right_source_sha256":"bf85aeec6652ef1621be3317f9d93c3516d4637a6fa09c1d2f5df2a1042150c7",
        "left_type_count":99,"right_type_count":98,
        "shared_type_count":49,"mention_count":32,
        "parity_vectors":512,
        "pair_schedule_sha256":"e507aed052f1e6eb35a161fda1b36b1405c4c4867edad8fdfebba7ba75c1310e",
        "parity_sha256":"62e6832c0cbae7e602cbd7a7906b70744bad06d9599088cdabb40b47d4f27fd2",
    }
}
SCENARIOS=frozenset(f"{family}:{n}" for family in FAMILIES for n in REPEATS)
ARMS=frozenset(("direct","paired"))
DESCRIPTIVE_FIRST={ "large_overlap":2,"large_disjoint":2,"small_overlap":4 }


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def audit_one(receipt):
    if type(receipt) is not dict or receipt.get("study")!="EXP048":
        raise ValueError("study ID changed")
    if receipt.get("checkout")!=ORIGINAL_CHECKOUT:
        raise ValueError("original exact checkout changed")
    if receipt.get("files_sha256")!=SOURCE_HASHES:
        raise ValueError("historical source identities changed")
    if (receipt.get("protocol"),receipt.get("python"))!=(1,"3.11.18"):
        raise ValueError("original protocol/Python changed")
    seed=receipt.get("hashseed")
    if seed not in ("0","123"):
        raise ValueError("unapproved hash seed")
    cpus=receipt.get("cpus")
    if (type(cpus) is not list or len(cpus)!=2 or
            not all(type(x) is int and x>=0 for x in cpus)
            or len(set(cpus))!=2):
        raise ValueError("exact two-CPU affinity invalid")
    if (receipt.get("families")!=list(FAMILIES) or
            receipt.get("repeats")!=list(REPEATS) or
            receipt.get("original_raw_observations")!=486):
        raise ValueError("frozen arm dimensions changed")
    if receipt.get("cases")!=EXPECTED_CASES:
        raise ValueError("exact source/feature parity cohort changed")
    rows=receipt.get("timings")
    if type(rows) is not dict or set(rows)!=SCENARIOS:
        raise ValueError("original workload missing")
    raw={}
    ratios={}
    for name,row in rows.items():
        if type(row) is not dict or set(row)!={"raw_ns","median_ns","direct_over_paired"}:
            raise ValueError("timing summary malformed")
        times=row["raw_ns"]
        if type(times) is not dict or set(times)!=ARMS:
            raise ValueError("timed arm omitted")
        for arm in ARMS:
            values=times[arm]
            if (type(values) is not list or len(values)!=9 or
                    any(type(x) is not int or x<=0 for x in values)):
                raise ValueError("nine positive original values mandatory")
        medians={arm:statistics.median(values) for arm,values in times.items()}
        if medians!=row["median_ns"]:
            raise ValueError("median does not match preserved observations")
        ratio=medians["direct"]/medians["paired"]
        if ratio!=row["direct_over_paired"]:
            raise ValueError("ratio differs from observed medians")
        raw[name]=times
        ratios[name]=ratio
    if (receipt.get("raw_timing_sha256")!=RAW_DIGEST[seed]
            or digest(raw)!=RAW_DIGEST[seed]):
        raise ValueError("original 486 timing values changed")
    for family in FAMILIES:
        if ratios[f"{family}:1"]>=1:
            raise ValueError("unfavorable one-comparison control discarded")
    if ratios["small_overlap:2"]>=1.05:
        raise ValueError("original small two-comparison nonqualified result lost")
    return ratios


def audit_bundle(bundle):
    if (type(bundle) is not dict or bundle.get("study")!="EXP048"
            or bundle.get("kind")!="preregistered-exact-checkout"
            or bundle.get("run_id")!=ORIGINAL_RUN
            or bundle.get("checkout")!=ORIGINAL_CHECKOUT):
        raise ValueError("original GitHub receipt wrapper malformed")
    rows=bundle.get("receipts")
    if type(rows) is not list or len(rows)!=2:
        raise ValueError("both original seeded receipts are required")
    if frozenset(x.get("job_id") for x in rows)!=ORIGINAL_JOBS:
        raise ValueError("original job ID mismatch")
    if set(x.get("receipt",{}).get("hashseed") for x in rows)!={"0","123"}:
        raise ValueError("both seeded observations must be retained")
    by_seed={x["receipt"]["hashseed"]:audit_one(x["receipt"]) for x in rows}
    first={}
    for family in FAMILIES:
        qualifies=[n for n in REPEATS if all(
            by_seed[seed][f"{family}:{n}"]>1.05 for seed in ("0","123")
        )]
        first[family]=qualifies[0] if qualifies else None
    if first!=DESCRIPTIVE_FIRST:
        raise ValueError("original descriptive crossover numbers changed")
    return {"ratios":by_seed,"first_qualifying_counts":first}


def audit_original():
    return audit_bundle(json.loads((HERE/"RECEIPTS_048.json").read_text()))


class SourcePairCrossoverAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads((HERE/"RECEIPTS_048.json").read_text())

    def test_all_972_original_values_and_three_crossovers(self):
        actual=audit_original()
        self.assertEqual(actual["first_qualifying_counts"],DESCRIPTIVE_FIRST)
        self.assertEqual(len(actual["ratios"]),2)
        self.assertEqual(len(actual["ratios"]["0"]),27)

    def test_original_raw_timing_corruption_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["timings"]["large_overlap:1"]["raw_ns"]["paired"][0]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_original_median_corruption_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"][1]["receipt"]["timings"]["small_overlap:4"]["median_ns"]["direct"]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_missing_scenario_arm_and_raw_value_rejected(self):
        x=copy.deepcopy(self.original)
        del x["receipts"][0]["receipt"]["timings"]["large_disjoint:2"]
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        del x["receipts"][1]["receipt"]["timings"]["small_overlap:256"]["raw_ns"]["direct"]
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["timings"]["large_overlap:32"]["raw_ns"]["paired"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_file_hash_and_case_parity_mutation_rejected(self):
        for key in ("files_sha256","cases","checkout","repeats"):
            x=copy.deepcopy(self.original)
            x["receipts"][0]["receipt"][key]="tampered"
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_seed_job_and_two_cpu_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][0]["job_id"]=0
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["cpus"]=[0]
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_seed_and_python_corruption_rejected(self):
        for key,val in (("hashseed","44"),("python","different")):
            x=copy.deepcopy(self.original)
            x["receipts"][1]["receipt"][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_unfavorable_one_pair_and_small_two_pair_not_discarded(self):
        original=audit_original()["ratios"]
        for seed in ("0","123"):
            self.assertTrue(all(original[seed][f"{family}:1"]<1
                                for family in FAMILIES))
            self.assertLess(original[seed]["small_overlap:2"],1.05)

    def test_no_default_promotion_or_dynamic_threshold_inference(self):
        self.assertEqual(audit_original()["first_qualifying_counts"],
                         {"large_overlap":2,"large_disjoint":2,"small_overlap":4})
        # The result is a descriptive observation, not a production policy.
        self.assertEqual(len(SCENARIOS),27)


if __name__=="__main__":
    unittest.main()
