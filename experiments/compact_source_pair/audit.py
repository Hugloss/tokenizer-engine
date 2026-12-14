"""EXP045 independent original exact source-pair timing receipt audit.

All raw timing observations and source/fixture SHA256s are pinned to the
original tested checkout, independent of later code changes. A mutation
cannot turn the observed one-off regression into a success.
"""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference


HERE=Path(__file__).resolve().parent
ORIGINAL_RUN=49384783891
ORIGINAL_CHECKOUT="530a0642792766910c7ffdb0c450e291a77bff68"
ORIGINAL_JOBS=frozenset((151992767148,151992767923))
SOURCES={
    "experiments/compact_source_pair/benchmark.py":
        "03cf059c8aa49991cfa2a0ec6d5c9d6ad031ec62f017798b4fa6e075ca5e6b6c",
    "src/tokenizer_engine/compact_source_pair.py":
        "b2542e433845cf284bcf155f1ad27538e298be532542aba183cbb0f8f02bc5a1",
    "src/tokenizer_engine/compact_context.py":
        "d688b6f61fca0970dcd120ead06bf60b60f6bb9f0de2710c078d61bfbe313271",
    "src/tokenizer_engine/context_document_index.py":
        "fb34fe16432a39999bf1b36e88460d31e41f83097189895aa6908a81aa87cc43",
}
FIXTURE_SHA256="600bf4b463ebfa229f0e59690119e354acae29f60e9f370f3c88b5897a50679b"
DOCUMENT_A="94f67d90873ae0fca3fb10471bbcaa24d5322c90498d2431062d667e8edff195"
DOCUMENT_B="798650119879864779dff04aea6201e8c37903513350e379c90d04168e165a17"
PARITY_SHA256="6fae4d88069ce9145e11025efc9c59ad938ac2d22202b4ddd4ff1b867541dc89"
RAW_DIGESTS={
    "0":"48961ac99444562d985014fe3464a82bdcb5daee141bbe807c54f5576f00a182",
    "123":"b4bfff088ce64dd12c267f6eb32c4a3636a464cdbdd9002fd6770eebb2053c90",
}
SCENARIOS=frozenset(("warm_four","cold_four","cold_one"))
ARMS=frozenset(("direct","paired"))


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def audit_one(receipt):
    if type(receipt) is not dict or receipt.get("study")!="EXP045":
        raise ValueError("study identity changed")
    if receipt.get("checkout")!=ORIGINAL_CHECKOUT:
        raise ValueError("original exact checkout identity changed")
    if receipt.get("files_sha256")!=SOURCES:
        raise ValueError("historical source-byte identities changed")
    if (receipt.get("protocol"),receipt.get("python"))!=(1,"3.11.18"):
        raise ValueError("protocol/Python identity changed")
    seed=receipt.get("hashseed")
    if seed not in ("0","123"):
        raise ValueError("not a preregistered seed")
    cpus=receipt.get("cpus")
    if (type(cpus) is not list or len(cpus)!=2 or
            not all(type(x) is int and x>=0 for x in cpus)
            or len(set(cpus))!=2):
        raise ValueError("strict two-CPU affinity not proven")
    if (
        receipt.get("clauses"),receipt.get("left_words"),
        receipt.get("right_words"),receipt.get("left_vocab"),
        receipt.get("right_vocab"),receipt.get("common_type_count"),
        receipt.get("mentions_per_document"),receipt.get("pairs"),
        receipt.get("consumers"),receipt.get("left_missing_total"),
        receipt.get("right_missing_total"),
        receipt.get("parity_vectors"),receipt.get("nonunit_whole_jaccard")
    )!=(768,3840,3072,1539,1538,769,128,256,4,64,64,512,512):
        raise ValueError("original source/control cohort dimensions changed")
    if (
        receipt.get("fixture_sha256"),receipt.get("left_source_sha256"),
        receipt.get("right_source_sha256"),receipt.get("parity_sha256")
    )!=(FIXTURE_SHA256,DOCUMENT_A,DOCUMENT_B,PARITY_SHA256):
        raise ValueError("source text/feature parity checksums changed")
    rows=receipt.get("runs")
    if type(rows) is not dict or set(rows)!=SCENARIOS:
        raise ValueError("incomplete original benchmark scenarios")
    raw={}
    ratios={}
    for name,row in rows.items():
        if type(row) is not dict or set(row)!={"raw_ns","median_ns","direct_over_paired"}:
            raise ValueError("original benchmark summary changed")
        times=row["raw_ns"]
        if type(times) is not dict or set(times)!=ARMS:
            raise ValueError("reference or candidate timing arm missing")
        for arm in ARMS:
            original=times[arm]
            if (type(original) is not list or len(original)!=9 or
                    any(type(x) is not int or x<=0 for x in original)):
                raise ValueError("original 9 timing samples malformed")
        medians={arm:statistics.median(values) for arm,values in times.items()}
        if medians!=row["median_ns"]:
            raise ValueError("reported medians inconsistent")
        ratio=medians["direct"]/medians["paired"]
        if row["direct_over_paired"]!=ratio:
            raise ValueError("reported ratio not supported by raw times")
        raw[name]=times
        ratios[name]=ratio
    if (receipt.get("raw_timing_sha256")!=RAW_DIGESTS[seed]
            or digest(raw)!=RAW_DIGESTS[seed]):
        raise ValueError("original raw timing digest mismatch")
    return ratios


def audit_bundle(bundle):
    if (type(bundle) is not dict or bundle.get("study")!="EXP045"
            or bundle.get("kind")!="preregistered-exact-checkout"
            or bundle.get("run_id")!=ORIGINAL_RUN
            or bundle.get("checkout")!=ORIGINAL_CHECKOUT):
        raise ValueError("original two-job evidence identity missing")
    rows=bundle.get("receipts")
    if type(rows) is not list or len(rows)!=2:
        raise ValueError("both original job receipts mandatory")
    if frozenset(x.get("job_id") for x in rows)!=ORIGINAL_JOBS:
        raise ValueError("original job identifiers changed")
    if set(x.get("receipt",{}).get("hashseed") for x in rows)!={"0","123"}:
        raise ValueError("both prespecified hash-seed jobs mandatory")
    results={x["receipt"]["hashseed"]:audit_one(x["receipt"]) for x in rows}
    for seed,ratios in results.items():
        if ratios["cold_four"]<=1.05:
            raise ValueError(f"qualified cold four-consumer gate failed: {seed}")
        if ratios["cold_one"]>=1.0:
            raise ValueError(f"negative single-use control lost: {seed}")
    return results


def audit_original():
    return audit_bundle(json.loads((HERE/"RECEIPTS_045.json").read_text()))


class SourcePairReceiptAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads((HERE/"RECEIPTS_045.json").read_text())

    def test_exact_original_two_seed_jobs_qualify(self):
        actual=audit_original()
        self.assertEqual(set(actual),{"0","123"})
        for seed in actual:
            self.assertGreater(actual[seed]["cold_four"],1.05)
            self.assertLess(actual[seed]["cold_one"],1.0)

    def test_original_timing_corruption_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["runs"]["warm_four"]["raw_ns"]["paired"][0]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_original_median_corruption_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"][0]["receipt"]["runs"]["cold_four"]["median_ns"]["direct"]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_file_and_checkout_corruption_rejected(self):
        for key in ("files_sha256","checkout","fixture_sha256",
                    "left_source_sha256","right_source_sha256","parity_sha256"):
            x=copy.deepcopy(self.original)
            x["receipts"][0]["receipt"][key]="tampered"
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_arm_and_raw_timing_rejected(self):
        x=copy.deepcopy(self.original)
        del x["receipts"][0]["receipt"]["runs"]["warm_four"]["raw_ns"]["direct"]
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][1]["receipt"]["runs"]["warm_four"]["raw_ns"]["paired"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_missing_original_job_or_seed_rejected(self):
        x=copy.deepcopy(self.original)
        x["receipts"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.original)
        x["receipts"][1]["job_id"]=0
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_cpu_hashseed_python_controls_rejected(self):
        for key,value in (("hashseed","44"),("cpus",[0]),
                          ("python","different")):
            x=copy.deepcopy(self.original)
            x["receipts"][0]["receipt"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_cohort_mutation_and_silent_negative_drop_rejected(self):
        for key,value in (("common_type_count",768),("pairs",255),
                          ("left_missing_total",0),("parity_vectors",511)):
            x=copy.deepcopy(self.original)
            x["receipts"][0]["receipt"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)
        x=copy.deepcopy(self.original)
        del x["receipts"][0]["receipt"]["runs"]["cold_one"]
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_historical_source_pins_are_independent_of_future_code(self):
        self.assertEqual(len(SOURCES),4)
        self.assertEqual(len(audit_original()),2)


if __name__=="__main__":
    unittest.main()
