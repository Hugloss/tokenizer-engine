"""EXP038 independent auditor for all original Unicode-source timing receipts.

This is a failed preregistered promotion gate. The source-pinned audit
deliberately rejects a forged 'qualified' conclusion; all arms and negative
multibyte observations must remain intact, without current-source re-timing.
"""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference

HERE=Path(__file__).resolve().parent
ORIGINAL_RUN=49374561666
ORIGINAL_CHECKOUT="bc485d6359d8bc235543b385e4a3eedec26d5a4d"
ORIGINAL_JOBS=frozenset((151956189623,151956190371))
SOURCE_SHA256={
    "experiments/utf8_offset_reuse/benchmark.py":
        "f4a527e3851bca333e00e15ddcc7f8f115c00a13d950a45a3ce9e34671581445",
    "experiments/utf8_offset_reuse/candidate.py":
        "1c9445fe0f59544b8746e1f45ce52720ab471c829f046737e9305413d0633f2a",
    "src/tokenizer_engine/sense_router.py":
        "5ba895b989b84e34bdb9986097fddbe9f6c5daba8806068b23adf5202943c94b",
    "src/tokenizer_engine/sense_fusion.py":
        "4da0b2ff12d8f2817969677e86db505f5a13f06eec5b7204c2bcf8c49ea40163",
}
FIXTURE_SHA256="19c2c24d9d22234eb2ae568ebef073c308165100cc38335f16049c62572c730e"
CASES={
    "ascii":(
        27040,4940,
        "c584aa4a6121d7f1a150a9407ceb00c0ab6fdb6f7d482686971a9568e7163904",
        "f8cd730aeeab52895e60e190804436fa443ab60a3ff9fe2d9a2adb0130884243",
    ),
    "swedish":(
        22990,2470,
        "cccefa1ccbafe45eb1d45dc6b7cfa10960ea75c7eb4b292c70ab89b101b0b546",
        "4d743b98045192db9b773a2ea646010f1fb9a5675dfd1c1fbd6a536e15c165c8",
    ),
    "multibyte":(
        13860,2420,
        "c6850ce857ca69f04a2e1d0856b86a1c3557bdbea505035d11d7d6f3318b0eb7",
        "dfd5cfe63a019489843f2eb72da5e9fafeaa76d8d913100c2fde8dccadee83d3",
    ),
    "mixed":(
        21390,3220,
        "3e520031b909e0444a1e2cdf2ad6d95141990d3c197435c2732a4d6adb99985c",
        "763cd5a5a024673d6f9e7c3d42d96c10d2cda5588611ff028712dba45e042bd0",
    ),
}
ARMS=frozenset(("legacy","lead","single"))
SCENARIOS=frozenset(CASES)


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def audit_one(receipt):
    if type(receipt) is not dict or receipt.get("study")!="EXP038":
        raise ValueError("study identity changed")
    if receipt.get("checkout")!=ORIGINAL_CHECKOUT:
        raise ValueError("original source commit identity invalid")
    if receipt.get("sources_sha256")!=SOURCE_SHA256:
        raise ValueError("original source-byte hashes changed")
    if (receipt.get("protocol"),receipt.get("python"))!=(1,"3.11.18"):
        raise ValueError("protocol/Python identity changed")
    if receipt.get("hashseed") not in ("0","123"):
        raise ValueError("hash seed must be preregistered")
    cpu=receipt.get("cpus")
    if (type(cpu) is not list or len(cpu)!=2 or
            not all(type(x) is int and x>=0 for x in cpu)
            or len(set(cpu))!=2):
        raise ValueError("exact two-CPU affinity not proven")
    if receipt.get("fixture_sha256")!=FIXTURE_SHA256:
        raise ValueError("source fixture changed")
    cases=receipt.get("cases")
    if type(cases) is not dict or set(cases)!=SCENARIOS:
        raise ValueError("source class missing")
    for name,expected in CASES.items():
        row=cases[name]
        if (type(row) is not dict or
                (row.get("codepoints"),row.get("word_count"),
                 row.get("text_sha256"),row.get("document_digest"))!=expected):
            raise ValueError(f"{name} source identity differs")

    runs=receipt.get("runs")
    if type(runs) is not dict or set(runs)!=SCENARIOS:
        raise ValueError("benchmark class missing")
    raw={}
    ratios={}
    for name,row in runs.items():
        if type(row) is not dict or set(row)!={
            "raw_ns","median_ns","legacy_over_lead",
            "legacy_over_single","lead_over_single"
        }:
            raise ValueError("benchmark summaries differ")
        times=row["raw_ns"]
        if type(times) is not dict or set(times)!=ARMS:
            raise ValueError("a benchmark arm was omitted")
        for arm in ARMS:
            values=times[arm]
            if (type(values) is not list or len(values)!=9 or
                    any(type(x) is not int or x<=0 for x in values)):
                raise ValueError("raw nine-run timings malformed")
        medians={arm:statistics.median(times[arm]) for arm in ARMS}
        if medians != row["median_ns"]:
            raise ValueError("timing medians inconsistent")
        if (row["legacy_over_lead"]!=medians["legacy"]/medians["lead"]
                or row["legacy_over_single"]!=
                    medians["legacy"]/medians["single"]
                or row["lead_over_single"]!=
                    medians["lead"]/medians["single"]):
            raise ValueError("reported ratios inconsistent")
        raw[name]=times
        ratios[name]=row["legacy_over_single"]
    if receipt.get("raw_timing_sha256")!=digest(raw):
        raise ValueError("raw timing digests differ")
    return ratios


def audit_bundle(bundle):
    if (type(bundle) is not dict or bundle.get("study")!="EXP038"
            or bundle.get("kind")!="preregistered-exact-checkout"
            or bundle.get("run_id")!=ORIGINAL_RUN
            or bundle.get("checkout")!=ORIGINAL_CHECKOUT):
        raise ValueError("original GitHub run/checkouts not fully specified")
    rows=bundle.get("receipts")
    if type(rows) is not list or len(rows)!=2:
        raise ValueError("both original jobs are mandatory")
    if frozenset(row.get("job_id") for row in rows)!=ORIGINAL_JOBS:
        raise ValueError("original job IDs missing")
    if set(row.get("receipt",{}).get("hashseed") for row in rows)!={"0","123"}:
        raise ValueError("both original hash seeds mandatory")
    results={x["receipt"]["hashseed"]:audit_one(x["receipt"]) for x in rows}
    for seed,ratios in results.items():
        if ratios["multibyte"]>=1.05:
            raise ValueError(f"false promotion: negative case {seed} omitted")
        if not all(ratios[k]>1 for k in SCENARIOS):
            raise ValueError("original positive-but-not-qualified observations changed")
    return results


def audit_original():
    return audit_bundle(json.loads((HERE/"RECEIPTS_038.json").read_text()))


class SourceUtf8ReceiptAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads((HERE/"RECEIPTS_038.json").read_text())

    def test_exact_two_source_pinned_seed_receipts_and_failed_gate(self):
        actual=audit_original()
        self.assertEqual(set(actual),{"0","123"})
        self.assertLess(actual["0"]["multibyte"],1.05)
        self.assertLess(actual["123"]["multibyte"],1.05)

    def test_raw_timing_corruption_rejected(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["receipt"]["runs"]["ascii"]["raw_ns"]["single"][1]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_median_corruption_rejected(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"][1]["receipt"]["runs"]["mixed"]["median_ns"]["legacy"]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_fixture_and_checkout_corruption_rejected(self):
        for key in ("sources_sha256","fixture_sha256","checkout"):
            x=copy.deepcopy(self.fixture)
            x["receipts"][0]["receipt"][key]="invalid"
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_original_class_source_identity_corruption_rejected(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["receipt"]["cases"]["multibyte"]["text_sha256"]="0"*64
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_missing_arm_and_raw_sample_rejected(self):
        x=copy.deepcopy(self.fixture)
        del x["receipts"][0]["receipt"]["runs"]["swedish"]["raw_ns"]["lead"]
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["receipt"]["runs"]["mixed"]["raw_ns"]["single"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_seed_and_two_cpu_controls_rejected(self):
        for key,val in (("hashseed","77"),("cpus",[0]),
                        ("python","different")):
            x=copy.deepcopy(self.fixture)
            x["receipts"][0]["receipt"][key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_seed_or_job_rejected(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["job_id"]=0
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_failed_gate_not_overridden_by_positive_cases(self):
        actual=audit_original()
        for seed in ("0","123"):
            self.assertTrue(all(actual[seed][k]>1.05 for k in
                                ("ascii","swedish","mixed")))
            self.assertLess(actual[seed]["multibyte"],1.05)


if __name__=="__main__":
    unittest.main()
