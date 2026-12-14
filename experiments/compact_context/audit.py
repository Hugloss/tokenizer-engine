"""EXP042 independent original-receipt auditor and corruption controls.

All completed pre-renumber job receipts are retained separately; historical
source hashes never depend on mutable main. No runtime source, raw timings,
median, acceptance gate or failed one-off case is silently overwritten.
"""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference


HERE=Path(__file__).resolve().parent
OFFICIAL_RUN=49383070747
OFFICIAL_COMMIT="0ff4741d96853dd3ba2a61412601efc2c8af0be3"
OFFICIAL_JOBS=frozenset((151986671129,151986671845))
HISTORICAL={
    49382945174:("3a6391dbefe369dc1c9057d827eb451211717e3d",
                 frozenset((151986217430,151986218054))),
    49383036945:("9eafa7abb7cf049665f01e2c93e29ac7e25800be",
                 frozenset((151986549611,151986550352))),
    49383043378:("e22689dc257f9a4d1ae9d63587a6fcae04a6210d",
                 frozenset((151986573039,151986573538))),
    49383052733:("199d990dfb520d9075da11ecca3e566e274651b8",
                 frozenset((151986606914,151986607488))),
    49383063173:("baaff54c7cdf7b8ad48039ac8a9b3895de43985a",
                 frozenset((151986642626,151986643375))),
}
ORIG_BENCH="07cd82df75c03ffeb93707c683666bf12804d36b0d905d229ad30f12cee7a067"
OFFICIAL_BENCH="9d88bc4b3ed6fd6007939101ae7b48abf64883af24a164da223726b6842605aa"
ORIG_IMPL="fc22fd9a88f1bf46a90b22785b82969085c1dec759033ffdb38dccc89cabc078"
RENAMED_IMPL="7749971303752290f65bda52dd045110dc29b7c0e4ea41d2fc95353bfceea4b9"
COMMON_FILES={
    "src/tokenizer_engine/context_document_index.py":
        "fb34fe16432a39999bf1b36e88460d31e41f83097189895aa6908a81aa87cc43",
    "src/tokenizer_engine/context_features.py":
        "2d3e80866d904f3b5316be081905efb10e8874dee55f28bc13631beb13459624",
    "src/tokenizer_engine/context_sets.py":
        "e50238ffdf82e7f924737e01807206ecf821b07545043fa46dafba616daa623e",
}
FIXTURE_SHA256="9d9878a38277bdfccf6fffaaed25476636cdbf38fefc142900f14f5d3d869bec"
SOURCE_SHA256="f73899a451089877200f1f449140afd66010df956a1a2f65d20785c9d6fc8247"
PARITY_SHA256="b5f570e081728903845a268410a6d6df2d5c47421c921758efba4a9a5eee5cdf"
ORIGINAL_TIMING_DIGESTS={
    (49382945174,"0"):"6f403239e7e17f48d59f9fc19d87b13acc6eaca7ae4f5729f5de5fea597eceff",
    (49382945174,"123"):"5c63aeb1c8099fa89685c6f9942f14a21e0b760c2eff7d376231c0917c6c8f4e",
    (49383036945,"0"):"2eb9579de57ee4d0995ba8da2030dcff8a81092a2ca3f0f899b98bef06e924d4",
    (49383036945,"123"):"e7548f5f58981d75dc300ebb29fe787b7b20276796aa310a2653d07afc7d5603",
    (49383043378,"0"):"8ed80091c7562ce3243041eb6b275ff2aa46d0aa7052e1f65d9cf3ab825afe10",
    (49383043378,"123"):"d731b3c161df8c531b5679587289139a213a78af051bda1d749dadc1565675c0",
    (49383052733,"0"):"219c64d123dc48987d52d582d1cdca78341258686464028ec439c3417a905c2a",
    (49383052733,"123"):"0cf516329319eb75cb5afad8b7621aa6f44b6e74e27a6f01282fa3ce07d2e873",
    (49383063173,"0"):"c401df64b895f233a7faa6aa000da5591e6034031d3afa82283fac8ea919fa47",
    (49383063173,"123"):"c888cf3f5cf4cf8b80fc392f0ef302fb6e5e10da050e300627b587b109d8d226",
    (49383070747,"0"):"266aa97dfcab6fcc46739e1e219eb2e884482664cc68bd58a94b698475724bd6",
    (49383070747,"123"):"74d3671509cedeabe103e1c4705031c3dc9a8e2282e18e0672863a0e97f42c05",
}
SCENARIOS=frozenset(("warm_many","cold_many","cold_one"))
ARMS=frozenset(("full","compact"))


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def expected_sources(runid):
    benchmark=OFFICIAL_BENCH if runid==OFFICIAL_RUN else ORIG_BENCH
    implementation=(RENAMED_IMPL if runid==OFFICIAL_RUN or
                    runid in (49383052733,49383063173) else ORIG_IMPL)
    return {
        "experiments/compact_context/benchmark.py":benchmark,
        "src/tokenizer_engine/compact_context.py":implementation,
        **COMMON_FILES,
    }


def audit_one(receipt,runid,original_checkout):
    kind="EXP042" if runid==OFFICIAL_RUN else "EXP039"
    if type(receipt) is not dict or receipt.get("study")!=kind:
        raise ValueError("original study identity missing")
    if receipt.get("checkout")!=original_checkout:
        raise ValueError("source exact checkout changed")
    if receipt.get("files_sha256")!=expected_sources(runid):
        raise ValueError("historical source identities changed")
    if (receipt.get("protocol"),receipt.get("python"))!=(1,"3.11.18"):
        raise ValueError("protocol/Python identity changed")
    seed=receipt.get("hashseed")
    if seed not in ("0","123"):
        raise ValueError("not a frozen seed")
    cpu=receipt.get("cpus")
    if (type(cpu) is not list or len(cpu)!=2 or
            not all(type(x) is int and x>=0 for x in cpu)
            or len(set(cpu))!=2):
        raise ValueError("strict two-CPU affinity not proven")
    if (receipt.get("word_count"),receipt.get("unique_vocabulary_count"),
        receipt.get("mentions"),receipt.get("pairs"),
        receipt.get("parity_vectors"),receipt.get("nonunit_whole_jaccard"),
        receipt.get("missing_types_total"))!=(2880,776,128,256,512,512,64):
        raise ValueError("source/parity cohort dimensions changed")
    if (receipt.get("fixture_sha256"),receipt.get("source_sha256"),
        receipt.get("parity_sha256"))!=(
            FIXTURE_SHA256,SOURCE_SHA256,PARITY_SHA256):
        raise ValueError("original fixture/source/feature parity changed")
    rows=receipt.get("runs")
    if type(rows) is not dict or set(rows)!=SCENARIOS:
        raise ValueError("incomplete original scenarios")
    raw={}
    ratios={}
    for name,row in rows.items():
        if type(row) is not dict or set(row)!={"raw_ns","median_ns","full_over_compact"}:
            raise ValueError("unexpected timing fields")
        times=row["raw_ns"]
        if type(times) is not dict or set(times)!=ARMS:
            raise ValueError("missing reference or candidate timing arm")
        for arm in ARMS:
            values=times[arm]
            if (type(values) is not list or len(values)!=9 or
                    any(type(x) is not int or x<=0 for x in values)):
                raise ValueError("original 9 timing observations malformed")
        expected={arm:statistics.median(times[arm]) for arm in ARMS}
        if row["median_ns"]!=expected:
            raise ValueError("timing medians don't match raw samples")
        ratio=expected["full"]/expected["compact"]
        if row["full_over_compact"]!=ratio:
            raise ValueError("reported speedup is inconsistent")
        raw[name]=times
        ratios[name]=ratio
    original_digest=ORIGINAL_TIMING_DIGESTS.get((runid,seed))
    if (not original_digest or receipt.get("raw_timing_sha256")!=original_digest
            or digest(raw)!=original_digest):
        raise ValueError("raw observations differ from original pinned digest")
    if not ratios["cold_one"]<1:
        raise ValueError("one-off cold regression was not preserved")
    return ratios


def audit_batch(bundle,runid):
    if (type(bundle) is not dict or bundle.get("run_id")!=runid):
        raise ValueError("original run identity missing")
    if type(bundle.get("receipts")) is not list or len(bundle["receipts"])!=2:
        raise ValueError("both original seeded jobs required")
    if runid==OFFICIAL_RUN:
        expected_checkout=OFFICIAL_COMMIT
        expected_jobs=OFFICIAL_JOBS
    else:
        expected_checkout,expected_jobs=HISTORICAL[runid]
    if bundle.get("checkout")!=expected_checkout:
        raise ValueError("original checkout identity mismatched")
    if frozenset(x.get("job_id") for x in bundle["receipts"])!=expected_jobs:
        raise ValueError("original GitHub job identities changed")
    seeds={x.get("receipt",{}).get("hashseed") for x in bundle["receipts"]}
    if seeds!={"0","123"}:
        raise ValueError("two independent seeded jobs missing")
    return {
        x["receipt"]["hashseed"]:
            audit_one(x["receipt"],runid,expected_checkout)
        for x in bundle["receipts"]
    }


def audit_original(*, official=None, history=None):
    if official is None:
        official=json.loads((HERE/"RECEIPTS_042.json").read_text())
    if history is None:
        history=json.loads((HERE/"PRE_RENUMBER_042.json").read_text())
    if (official.get("study"),official.get("kind"))!=(
        "EXP042","official-renumbered-preregistered-exact-checkout"):
        raise ValueError("official acceptance data misidentified")
    if (history.get("study"),history.get("original_label"),
        history.get("kind"))!=(
        "EXP042","EXP039","pre-renumber-complete-unplanned-replays"):
        raise ValueError("pre-renumber source history omitted")
    if type(history.get("runs")) is not list or len(history["runs"])!=5:
        raise ValueError("all five complete pre-renumber runs mandatory")
    if {r.get("run_id") for r in history["runs"]}!=set(HISTORICAL):
        raise ValueError("historical run selection cannot change")
    result=audit_batch(official,OFFICIAL_RUN)
    for seed,comparisons in result.items():
        if comparisons["cold_many"]<=1.05:
            raise ValueError(f"official cold batch gate failed for seed {seed}")
    replay={row["run_id"]:audit_batch(row,row["run_id"])
            for row in history["runs"]}
    return {"official":result,"historical":replay}


class OriginalCompactContextReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.official=json.loads((HERE/"RECEIPTS_042.json").read_text())
        cls.pre=json.loads((HERE/"PRE_RENUMBER_042.json").read_text())

    def test_all_twelve_original_job_receipts_and_gate(self):
        result=audit_original()
        self.assertEqual(len(result["official"]),2)
        self.assertEqual(len(result["historical"]),5)
        self.assertTrue(all(x["cold_many"]>1.05
                            for x in result["official"].values()))

    def test_original_raw_timing_corruption_rejected(self):
        x=copy.deepcopy(self.official)
        x["receipts"][0]["receipt"]["runs"]["warm_many"]["raw_ns"]["compact"][0]+=1
        with self.assertRaises(ValueError):
            audit_batch(x,OFFICIAL_RUN)

    def test_historical_sample_corruption_rejected(self):
        x=copy.deepcopy(self.pre["runs"][3])
        x["receipts"][0]["receipt"]["runs"]["cold_many"]["raw_ns"]["full"][2]+=1
        with self.assertRaises(ValueError):
            audit_batch(x,x["run_id"])

    def test_mutated_median_rejected(self):
        x=copy.deepcopy(self.official)
        x["receipts"][0]["receipt"]["runs"]["cold_one"]["median_ns"]["full"]+=1
        with self.assertRaises(ValueError):
            audit_batch(x,OFFICIAL_RUN)

    def test_wrong_parity_source_and_checkout_rejected(self):
        for key in ("fixture_sha256","source_sha256","parity_sha256",
                    "files_sha256","checkout"):
            x=copy.deepcopy(self.official)
            x["receipts"][0]["receipt"][key]="forged"
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_batch(x,OFFICIAL_RUN)

    def test_one_missing_arm_or_timing_rejected(self):
        x=copy.deepcopy(self.official)
        del x["receipts"][0]["receipt"]["runs"]["warm_many"]["raw_ns"]["compact"]
        with self.assertRaises(ValueError):
            audit_batch(x,OFFICIAL_RUN)
        x=copy.deepcopy(self.official)
        x["receipts"][0]["receipt"]["runs"]["warm_many"]["raw_ns"]["compact"].pop()
        with self.assertRaises(ValueError):
            audit_batch(x,OFFICIAL_RUN)

    def test_missing_original_run_seed_and_job_rejected(self):
        x=copy.deepcopy(self.official)
        x["receipts"].pop()
        with self.assertRaises(ValueError):
            audit_batch(x,OFFICIAL_RUN)
        x=copy.deepcopy(self.official)
        x["receipts"][0]["job_id"]=0
        with self.assertRaises(ValueError):
            audit_batch(x,OFFICIAL_RUN)
        x=copy.deepcopy(self.pre)
        x["runs"].pop()
        with self.assertRaises(ValueError):
            audit_original(history=x)
        x=copy.deepcopy(self.pre)
        x["runs"][0]["run_id"]=999
        with self.assertRaises(ValueError):
            audit_original(history=x)

    def test_invalid_cpu_hashseed_python_rejected(self):
        for key,value in (("hashseed","44"),("cpus",[0]),
                          ("python","different")):
            x=copy.deepcopy(self.official)
            x["receipts"][0]["receipt"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_batch(x,OFFICIAL_RUN)

    def test_unqualified_oneoff_regression_is_not_discarded(self):
        result=audit_original()
        for cohort in [result["official"],*result["historical"].values()]:
            for seed in ("0","123"):
                self.assertLess(cohort[seed]["cold_one"],1.0)


if __name__=="__main__":
    unittest.main()
