"""Independent EXP029 original receipt, source-pin, and exact snapshot auditor.

No trained model, publisher corpus, downloads or timed reruns. This module
recreates synthetic fixture mathematics separately from the benchmark source.
"""
import hashlib
import json
from pathlib import Path
import statistics

from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    prepare_binary_evaluation, compare_binary_evaluations,
)
from tokenizer_engine.binary_gold_reuse import (
    compile_binary_gold_cohort, prepare_predictions_for_cohort,
)

ROOT=Path(__file__).resolve().parents[2]
ARCHIVE=Path(__file__).with_name("receipt_029.json")
ORIGINAL_SHA256="1e75920e979b53896c5f3e408cff6b5375e1439c862d6ac0cee8ec6830ec55fb"
SOURCE_COMMIT="816e6300340ca434b141a98c0300f2d0e179d506"
PINNED_SOURCE={
    "experiments/binary_gold_reuse/benchmark.py":
        "f221b282fa8d6062de638fa0d41912c47d93af81f96d5c510d85b4e3cd932992",
    "src/tokenizer_engine/binary_gold_reuse.py":
        "a567d97d09e7994dbda4e493096baceeb20dff3096af9faf4ff980f03993c643",
    "src/tokenizer_engine/context_pair.py":
        "fb78e3201da7621b76f0325dd649b61af7ffa6a8574d3a85fde281014c6dce7b",
    "src/tokenizer_engine/paired_binary_eval.py":
        "134aaddf597643a75545b9f8b4e9ec373fd4f01756c0b83373174eb9a56b76ea",
    "tests/test_binary_gold_reuse.py":
        "2e871f180064964aa1b0276e282169e4ed3d8b9607e760f7fb7f16f50175db26",
}
N=999
WIDTHS=(1,4,8,16)
ROUNDS=9


def require(ok, message):
    if not ok:
        raise ValueError("EXP029 audit: "+message)


def original_receipt(path=ARCHIVE):
    raw=Path(path).read_bytes()
    require(len(raw)<100_000, "original receipt over limit")
    require(hashlib.sha256(raw).hexdigest()==ORIGINAL_SHA256,
            "original receipt SHA256 mismatch")
    return json.loads(raw)


def source_fixture_independent():
    ids=tuple(f"fictional:{i:04d}:"+("🐎" if i%7==0 else "å")
              for i in range(N))
    gold=tuple(i%2==0 for i in range(N))
    preds=tuple(
        tuple(None if (i+j*3)%29==0
              else bool((i*17+j*11+(i//7))%19<10)
              for i in range(N))
        for j in range(16))
    return ids,gold,preds


def medians(pairs):
    old=statistics.median(p["repeated_source_ns"] for p in pairs)
    cold=statistics.median(p["compiled_cold_ns"] for p in pairs)
    warm=statistics.median(p["compiled_warm_ns"] for p in pairs)
    return {
        "repeated_source_median_ns":old,
        "compiled_cold_median_ns":cold,
        "compiled_warm_median_ns":warm,
        "compiled_cold_speedup":old/cold,
        "compiled_warm_speedup_excluding_build":old/warm,
        "compiled_cold_regression":cold>old,
        "compiled_warm_regression":warm>old,
        "cold_meets_1_05x_gate":old/cold>=1.05,
    }


def check_record(rec, *, verify_files=True, verify_outputs=True,
                 verify_raw_receipt=True):
    require(type(rec) is dict and rec.get("study")=="EXP029" and
            rec.get("scope")=="synthetic_binary_cohort_component_only_no_model_fits",
            "study identity")
    if verify_raw_receipt:
        data=(json.dumps(rec,sort_keys=True,ensure_ascii=False,
                         separators=(",",":"),allow_nan=False)+"\n").encode()
        require(hashlib.sha256(data).hexdigest()==ORIGINAL_SHA256,
                "original raw observations changed")
    require(rec["source_commit"]==SOURCE_COMMIT and
            rec["source_sha256"]==PINNED_SOURCE,
            "frozen source hashes/commit differ")
    require(rec["hash_seed"]=="0" and rec["python"].startswith("3.13.") and
            rec["cpu_affinity"]==[0,1] and rec["original_cases"]==N and
            tuple(rec["widths"])==WIDTHS and rec["rounds"]==ROUNDS,
            "original two-core and synthetic workload")
    require(rec["original_swedish_examples_or_model_fits"]==0 and
            rec["language_model_quality_claim"] is False,
            "unsupported language-model or model-fitting claims")
    require(type(rec["first_original_source_preparation_ns"]) is int and
            rec["first_original_source_preparation_ns"]>0 and
            type(rec["first_cohort_compile_ns"]) is int and
            rec["first_cohort_compile_ns"]>0,
            "original initial build samples")
    require(len(rec["arms"])==len(WIDTHS), "missing original width arm")
    if verify_files:
        for path, digest in PINNED_SOURCE.items():
            require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,
                    "altered frozen source: "+path)

    ids,gold,predictions=source_fixture_independent()
    expected_ids_sha=hashlib.sha256(json.dumps(
        ids,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    require(rec["source_case_ids_sha256"]==expected_ids_sha,
            "source identity changed")
    base=prepare_binary_evaluation(
        (PairOutcome(case_id,g,None) for case_id,g in zip(ids,gold)),
        "fictional-EXP029-source-v1")
    require(rec["gold_sha256"]==base.gold_sha256,
            "gold/source fingerprint changed")
    compiled=compile_binary_gold_cohort(base)
    output_checks=0
    for index,width in enumerate(WIDTHS):
        arm=rec["arms"][index]
        require(arm["width"]==width and arm["original_cases"]==N,
                "wrong study width/rows")
        pairs=arm["paired_timings"]
        require(type(pairs) is list and len(pairs)==ROUNDS,
                "missing original paired observations")
        for i,pair in enumerate(pairs):
            order="repeated,cold" if i%2==0 else "cold,repeated"
            require(pair["pair"]==i and pair["order"]==order and
                    pair["model_count_checksum"]==width and
                    pair["full_output_sha256"]==arm["model_snapshot_sha256"],
                    "wrong paired timing order or model checksum")
            require(all(type(pair[key]) is int and pair[key]>0
                        for key in ("repeated_source_ns","compiled_cold_ns",
                                    "compiled_warm_ns")),
                    "invalid original timing")
        require(arm["summary"]==medians(pairs),
                "forged cold/warm timing arithmetic")
        if verify_outputs:
            original=[]
            new=[]
            for prediction in predictions[:width]:
                first=prepare_binary_evaluation(
                    (PairOutcome(i,g,p) for i,g,p in zip(ids,gold,prediction)),
                    "fictional-EXP029-source-v1")
                second=prepare_predictions_for_cohort(compiled,prediction)
                require(first==second and
                        first.decision_sha256==second.decision_sha256,
                        "original WSD007 binary snapshot drift")
                original.append(first);new.append(second)
                output_checks+=1
            if original:
                for j in range(width):
                    require(compare_binary_evaluations(original[0],original[j])==
                            compare_binary_evaluations(new[0],new[j]),
                            "original WSD007 paired exact result differs")
            signature=tuple((snapshot.size,snapshot.gold_sha256,
                             snapshot.decision_sha256) for snapshot in original)
            digest=hashlib.sha256(json.dumps(
                signature,separators=(",",":")).encode()).hexdigest()
            require(digest==arm["model_snapshot_sha256"],
                    "original full snapshot output hash changed")
    return {
        "study":"EXP029",
        "status":"verified_synthetic_component_opt_in_with_one_shot_regression",
        "original_raw_paired_timing_rounds":sum(len(a["paired_timings"])
                                                for a in rec["arms"]),
        "full_original_model_snapshot_comparisons":output_checks,
        "cold_speedups":{str(a["width"]):a["summary"]["compiled_cold_speedup"]
                         for a in rec["arms"]},
        "model_or_language_promotion":False,
    }


if __name__=="__main__":
    print(json.dumps(check_record(original_receipt()),sort_keys=True))
