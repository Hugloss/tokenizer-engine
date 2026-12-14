"""Independently verify the incidental complete EXP046 replay.

The additional completed run was triggered by committing the primary
receipt. It is not a second preregistered acceptance trial; it is retained
without pooling, cherry-picking or editing the original 27 observations.
"""
import hashlib
import json
import math
from pathlib import Path
import statistics

from audit import (audit_file, require, independent_pair_hash, validate_sources)
from experiments.stable_score_reuse.benchmark import cohorts, freeze_hash


ROOT = Path(__file__).resolve().parents[2]
REPLAY_COMMIT = "caff42efde1bd73540d4a0d897df220f34acc1f5"
REPLAY_SHA256 = "0f6258fe95865e6818f5a7ec9e7cca33d012c75a4e611a00af3335919adf94f2"
NAMES = ("sparse_mixed", "dense_repeated", "distinct_negative")


def replay_data(value, *, strict_sha=True, check_sources=False):
    require(type(value) is dict, "replay root must be object")
    if strict_sha:
        canon=(json.dumps(value,indent=2,sort_keys=True)+"\n").encode("utf-8")
        require(hashlib.sha256(canon).hexdigest()==REPLAY_SHA256,
                "complete original incidental receipt modified")
    require(value.get("experiment")=="EXP046","original experiment identity")
    require(value.get("source_commit")==REPLAY_COMMIT,"original replay checkout identity")
    require(value.get("rounds")==9 and value.get("seed")==46046,
            "original replay round/seed")
    require(value.get("hashseed")=="0" and value.get("cpu_affinity")==[0,1],
            "replay hashseed/two-core affinity")
    require(value.get("python")=="3.11.18","original Python runtime")
    require(type(value.get("arms")) is list and len(value["arms"])==3,
            "replay must retain three original arms")
    if check_sources:
        validate_sources()
    primary=json.loads(
        (ROOT/"experiments/exact_prefix_keys/receipt_046.json").read_text(
            encoding="utf-8"))
    audit_file(check_sources=False,recompute=False)
    require(value.get("source")==primary["source"],
            "replay used different benchmark/fixture source")
    checked=0
    for target,(name,model,words,lexicon),arm,original in zip(
            NAMES,cohorts(),value["arms"],primary["arms"],strict=True):
        require(name==target and type(arm) is dict and arm.get("name")==name,
                "replay arm identity/order")
        require(arm.get("fixture_sha256")==freeze_hash(lexicon,words)
                and arm.get("fixture_sha256")==original["fixture_sha256"],
                "replay fixture changed")
        require(arm.get("words")==len(words)==64
                and arm.get("lexicon_size")==len(lexicon),"replay workload size")
        require(arm.get("public_identity_sha256")==original["public_identity_sha256"],
                "replay public output differs")
        for key in ("source_edges","examined_updates","atomic_evaluations"):
            require(type(arm.get(key)) is int
                    and arm[key]==original[key],"replay source-work drift: "+key)
        require(arm.get("representative_rank_function_calls")
                ==original["representative_rank_function_calls"],
                "replay key-call diagnostic changed")
        require(arm.get("full_public_identity_equal") is True,
                "replay public result parity failed")
        pairs=arm.get("raw_pairs")
        require(type(pairs) is list and len(pairs)==9,
                "replay missing original paired observations")
        for i,pair in enumerate(pairs):
            order=(["ordered","ordered_prefix_keys"] if i%2==0
                   else ["ordered_prefix_keys","ordered"])
            require(type(pair) is dict
                    and type(pair.get("iteration")) is int
                    and pair["iteration"]==i and pair.get("order")==order,
                    "replay alternation or round identity")
            for key in ("ordered_ns","prefix_ns"):
                require(type(pair.get(key)) is int and pair[key]>0,
                        "invalid raw replay timing: "+key)
            require(pair.get("pair_sha256")==independent_pair_hash(
                name,i,order,pair["ordered_ns"],pair["prefix_ns"]),
                "replay raw timing/hash changed")
        a=statistics.median(p["ordered_ns"] for p in pairs)
        b=statistics.median(p["prefix_ns"] for p in pairs)
        require(arm.get("median_ordered_ns")==a
                and arm.get("median_prefix_ns")==b,"replay median arithmetic")
        ratio=arm.get("incremental_speedup")
        require(type(ratio) is float and math.isfinite(ratio)
                and math.isclose(ratio,a/b,rel_tol=1e-14),
                "replay relative speedup arithmetic")
        checked+=len(pairs)
    require(value["arms"][1]["incremental_speedup"]>1.05,
            "replay dense observed positive control changed")
    require(value["arms"][0]["incremental_speedup"]<1.0,
            "replay sparse observed regression changed")
    return {"incidental_pairs":checked,"arms":3,"source_checked":check_sources,
            "strict_replay_sha":strict_sha,"pooled_with_primary":False}


def audit_replay(path=None, *, check_sources=False):
    source=(Path(path) if path is not None else
            ROOT/"experiments/exact_prefix_keys/receipt_046_replay1.json")
    raw=source.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==REPLAY_SHA256,
            "original incidental receipt bytes changed")
    return replay_data(json.loads(raw),strict_sha=True,check_sources=check_sources)


if __name__=="__main__":
    print(audit_replay(check_sources=True))
