"""EXP044 — independent archived negative-result evidence audit.

The measured candidate was deliberately NOT promoted because the frozen dense
1.05x acceptance threshold failed. Full original source and tests remain as
exact-byte archive files, not as executable default/package tests.
"""
import hashlib
import json
import math
from pathlib import Path
import statistics

from experiments.stable_score_reuse.benchmark import cohorts, freeze_hash


ROOT=Path(__file__).resolve().parents[2]
FROZEN_COMMIT="b1c3f8d5cedc30a5e897e0235e835a04751c29bf"
ORIGINAL_SHA256="3393c30d8be7651fa524a276b34f9e2ddb7df01c22beac278492bde5211151d4"
BENCHMARK_SHA256="9e4a147d7c0597c10535e8cf284d92859c3dd18daf0498f0d7b13bcf6e55be5e"
FIXTURE_SOURCE_SHA256="9da45086df2305ee776f8508db7b1a38365dc94fb7e47ebe842ce92ee757b110"
EXPECTED_NAMES=("sparse_mixed","dense_repeated","distinct_negative")
ORIGINAL_BLOBS={
    "experiments/exact_score_floor/archive/experimental_stable_compound_rank.py.txt":"ed40786122f0b48943f038985fba7bca339b30fb",
    "experiments/exact_score_floor/archive/original_test_exact_score_floor.py.txt":"407fba8854bc6601e7b8129ad4ea64ac8760f428",
    "experiments/exact_score_floor/benchmark.py":"cf00a1abaed42ba98c61e43e920aac35dfaa0039",
    "experiments/stable_score_reuse/benchmark.py":"d774970a1a8a320c50e4e8bf5f296ba575ef1381",
    "src/tokenizer_engine/compounds.py":"e8cd302c06a05907dfda2910c6a80a129a260f49",
    "src/tokenizer_engine/utf8.py":"da130cb7bde58db63295dcc0fb86cdb9d96e1033",
}
RESTORED_PRODUCTION_SHA="86a05d9db92c28f72b9bdc442fdf3c1895f794aa"


def require(condition,message):
    if not condition:
        raise ValueError("EXP044 evidence: "+message)


def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()


def validate_sources():
    for path,sha in ORIGINAL_BLOBS.items():
        require(git_blob((ROOT/path).read_bytes())==sha,
                "original archived source blob mismatch: "+path)
    require(git_blob((ROOT/"src/tokenizer_engine/stable_compound_rank.py").read_bytes())
            ==RESTORED_PRODUCTION_SHA,
            "original merged EXP039 ranking source was not restored")
    require(hashlib.sha256(
        (ROOT/"experiments/exact_score_floor/benchmark.py").read_bytes()
    ).hexdigest()==BENCHMARK_SHA256,"original benchmark changed")
    require(hashlib.sha256(
        (ROOT/"experiments/stable_score_reuse/benchmark.py").read_bytes()
    ).hexdigest()==FIXTURE_SOURCE_SHA256,"frozen fixture changed")


def canonical_original(rec):
    return (json.dumps(rec,sort_keys=True,indent=2)+"\n").encode("utf-8")


def independent_pair_digest(name,i,order,a,b):
    s=("EXP044|"+name+"|"+str(i)+"|"+",".join(order)+"|"
       +str(a)+"|"+str(b)+"\n")
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def audit_data(rec,*,strict_original=True,check_sources=False):
    require(type(rec) is dict,"receipt must be an object")
    if strict_original:
        require(hashlib.sha256(canonical_original(rec)).hexdigest()==ORIGINAL_SHA256,
                "original complete receipt SHA256 mismatch")
    require(rec.get("experiment")=="EXP044","experiment identity")
    require(rec.get("source_commit")==FROZEN_COMMIT,"original checkout identity")
    require(rec.get("seed")==44044 and rec.get("rounds")==9,
            "seed/round budget")
    require(rec.get("hashseed")=="0" and rec.get("cpu_affinity")==[0,1],
            "original hashseed/CPU affinity")
    require(rec.get("python")=="3.11.18","original Python identity")
    require(type(rec.get("platform")) is str and bool(rec["platform"]),
            "original platform identity")
    require(rec.get("source")=={
        "benchmark_sha256":BENCHMARK_SHA256,
        "fixture_source_sha256":FIXTURE_SOURCE_SHA256,
    },"benchmark/fixture source identity")
    require(type(rec.get("arms")) is list and len(rec["arms"])==3,
            "original three-arm budget")
    if check_sources:
        validate_sources()
    checked=0
    for target,(name,model,words,lexicon),arm in zip(
            EXPECTED_NAMES,cohorts(),rec["arms"]):
        require(target==name and arm.get("name")==name,"arm name/order")
        require(arm.get("words")==len(words)==64,"original word count")
        require(arm.get("lexicon_size")==len(lexicon),"lexicon size")
        require(arm.get("fixture_sha256")==freeze_hash(lexicon,words),
                "frozen fixture hash")
        require(arm.get("all_full_public_results_equal") is True,
                "full public-result parity")
        for field in ("source_edges","examined_updates","atomic_evaluations"):
            require(type(arm.get(field)) is int and arm[field]>=0,
                    "invalid original work count "+field)
        require(arm["source_edges"]==arm["atomic_evaluations"],
                "default reference arithmetic work changed")
        calls=arm.get("representative_key_calls")
        require(type(calls) is dict
                and set(calls)=={"ordered","ordered_score_floor"}
                and all(type(v) is int and v>=0 for v in calls.values()),
                "ranking-key observation missing")
        pairs=arm.get("raw_pairs")
        require(type(pairs) is list and len(pairs)==9,
                "missing original raw pairs")
        for i,pair in enumerate(pairs):
            order=["ordered","ordered_score_floor"] if i%2==0 else [
                "ordered_score_floor","ordered"
            ]
            require(type(pair) is dict and type(pair.get("iteration")) is int
                    and pair["iteration"]==i and pair.get("order")==order,
                    "paired method alternation")
            for key in ("ordered_ns","floor_ns"):
                require(type(pair.get(key)) is int and pair[key]>0,
                        "invalid raw timing "+key)
            require(pair.get("pair_sha256")==independent_pair_digest(
                name,i,order,pair["ordered_ns"],pair["floor_ns"]),
                "original raw pair SHA256 drift")
        a=statistics.median(p["ordered_ns"] for p in pairs)
        b=statistics.median(p["floor_ns"] for p in pairs)
        require(arm.get("median_ordered_ns")==a
                and arm.get("median_floor_ns")==b,"median arithmetic")
        ratio=arm.get("incremental_speedup")
        require(type(ratio) is float and math.isfinite(ratio)
                and math.isclose(ratio,a/b,rel_tol=1e-14),
                "incremental ratio arithmetic")
        checked+=len(pairs)
    # This is a negative acceptance result, not a passed promotion.
    dense=rec["arms"][1]
    require(dense["incremental_speedup"]<1.05,
            "frozen dense admission was NOT rejected as recorded")
    return {
        "original_pairs":checked,"arms":3,"original_source_checked":check_sources,
        "strict_original_sha":strict_original,"dense_threshold_1_05":"failed",
        "production_candidate_promoted":False,
    }


def audit_file(path=None,*,check_sources=False):
    file=Path(path) if path is not None else (
        ROOT/"experiments/exact_score_floor/receipt_044.json")
    original=file.read_bytes()
    require(hashlib.sha256(original).hexdigest()==ORIGINAL_SHA256,
            "archived original bytes changed")
    return audit_data(json.loads(original),strict_original=True,
                      check_sources=check_sources)


if __name__=="__main__":
    print(audit_file(check_sources=True))
