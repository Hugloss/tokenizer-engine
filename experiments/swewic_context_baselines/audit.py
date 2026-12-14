"""Independent WSD006 offline receipt/provenance and arithmetic auditor.

No publisher sentences, gold row IDs or trained weights are embedded here.
Original candidate source blobs, original numerical outputs and all completed
timing pairs remain bound by independent exact raw-file SHA-256 checks.
"""
from pathlib import Path
import hashlib
import json
import math
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REAL_PATH = HERE / "receipt_WSD006.json"
BENCH_PATH = HERE / "receipt_reuse_WSD006.json"
REAL_SHA256 = "e8653301b3ee265e0b72b3a3333901101d2d2d6d08a847cd97fc22e0d718d811"
BENCH_SHA256 = "c0f100106e512e5d50855326ef354b6a1668f16716741b157aa386bb8f94214e"
FROZEN_SOURCE = "8bd277d7ad794b5947a07114b78469f0d686b2f9"
MODEL_SHA = "7dda619dd0dce38723c48e3c89f58b4d62ce7c7090c251a922a268b509d13d9e"
FEATURE_SHA = {
    "train": "a8f5804b525dc078825547f712cce9e0edf8b3a4e7155929c943684ea68d6fa7",
    "dev": "43ed88e8803ed315ce3138c55da2d804f2351205d0f9bf34e29e3226a5f3c290",
    "test": "05b27039b3e1cc870ae94b0235d8b3fb02798a45df824bd8abcee41abe6aa9ff",
}
BLOBS = {
    "src/tokenizer_engine/context_features.py": "4d7bcf5aeedc48fe132a3bcf2e93e427684fef99",
    "experiments/swewic_context_baselines/model.py": "1d148a1b23bf7ba654848cca36d5e404ac11f45b",
    "experiments/swewic_context_baselines/evaluate.py": "f173f88d4308daf90bf2d2648a2a7fa571795197",
    "experiments/swewic_context_baselines/benchmark.py": "b003eabd704394767b0c1d9dc9608abe7e3260bc",
    "experiments/swewic_context_baselines/test_model.py": "d5086671c37ede0c6badb5b389715bc8f401f8d3",
    "tests/test_context_features.py": "58c41fb1a153f19bcc06108460cdb311bd355af0",
    "experiments/swewic_evaluation/source_preflight.py": "163ef189ea41b1d33f803621d86252fe9533e4dd",
    "experiments/swewic_evaluation/inspect_publisher_zip.py": "4f469048112f644d124ac138b3b34e12a398cc1b",
}
COHORTS = {
    "development_500": (500, 250, 250),
    "original_test_1000_contaminated_diagnostic": (1000, 500, 500),
    "exact_pair_clean_test_999": (999, 500, 499),
    "router_eligible_clean_test_997": (997, 500, 497),
}
MODELS = ("B0_always_same", "B1_fixed_jaccard", "B2_train_logistic")


def require(ok, message):
    if not ok:
        raise ValueError("WSD006 audit: " + message)


def sha256(data: bytes):
    return hashlib.sha256(data).hexdigest()


def git_blob(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode() + b"\0" + raw
    ).hexdigest()


def read_original(path: Path, expected_digest: str) -> dict:
    raw = Path(path).read_bytes()
    require(len(raw) < 100_000, "oversized original receipt")
    require(sha256(raw) == expected_digest, "original raw receipt SHA256 mismatch")
    return json.loads(raw)


def wilson(success, total):
    z = 1.959963984540054
    p = success/total
    z2 = z*z
    center = (p+z2/(2*total))/(1+z2/total)
    half = z*math.sqrt(p*(1-p)/total+z2/(4*total*total))/(1+z2/total)
    return [max(0.,center-half),min(1.,center+half)]


def mcnemar_always_same_vs_model(clean_model):
    """Exact two-sided discordant-case comparison, not Wilson vs fixed 0.5."""
    wins = clean_model["negative_correct"]
    losses = clean_model["positive_total"] - clean_model["positive_correct"]
    n = wins + losses
    pvalue = min(1., 2*sum(math.comb(n,k) for k in range(min(wins,losses)+1)) / 2**n)
    return {"improved_cases":wins,"harmed_cases":losses,
            "net_gain":wins-losses,"exact_two_sided_p":pvalue}


def check_real(real: dict, *, source_check=True):
    require(real["kind"] == "WSD006_real_swedish_binary_pair_predictions_level2_no_sense_ids",
            "model-result identity")
    require(real["source_commit"] == FROZEN_SOURCE and real["hash_seed"] == "0",
            "source freeze/hash seed")
    require(real["cpu_affinity"] == [0,1] and real["python"].startswith("3.13."),
            "controlled two-core source environment")
    require(real["swewic_zip_sha256"] ==
            "5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1",
            "source ZIP identity")
    require(real["train_rows"] == 4486 and real["dev_rows"] == 500 and
            real["test_rows"] == 1000, "source split populations")
    require(real["known_dev_test_overlap_case_ids"] == [["dev:4","test:455"]]
            and real["clean_case_ids_sha256"] ==
            "647cd74723ca989e8421ef12fa768c1f8f6ce3aa843347be2826e01c3bf4ed57",
            "exact-pair contamination qualification")
    require(real["model_sha256_without_weights"] == MODEL_SHA,
            "frozen trained-model identity")
    require(real["train_features_sha256"] == FEATURE_SHA["train"] and
            real["development_features_sha256"] == FEATURE_SHA["dev"] and
            real["test_features_sha256"] == FEATURE_SHA["test"],
            "frozen numerical feature identity")
    require(real["selected_threshold_dev_only"] == 0.5 and
            real["dev_selected_correct"] == 279 and
            real["train_steps"] == 250 and
            real["fixed_learning_rate"] == 0.25 and
            real["fixed_l2"] == 0.03 and
            real["dev_threshold_search"] == [0.35,0.40,0.45,0.50,0.55,0.60,0.65],
            "train-only model and dev-only selection")
    require(real["model_weights_or_original_sentences_committed"] is False
            and real["generative_tokenizer_quality_claim"] is False
            and real["natural_swedish_model"] is True,
            "inaccurate source/model claims")
    require(set(real["scores"]) == set(COHORTS), "missing benchmark cohort")
    for cohort, (total, positives, negatives) in COHORTS.items():
        scores = real["scores"][cohort]
        require(set(scores)==set(MODELS), "missing model arm")
        for model, result in scores.items():
            require(result["total"] == total and result["selected"] == total and
                    result["abstained"] == 0 and result["coverage"] == 1.,
                    "wrong test denominator/coverage")
            require(result["positive_total"] == positives and
                    result["negative_total"] == negatives and
                    result["correct"] + result["errors"] == total and
                    result["correct"] ==
                    result["positive_correct"]+result["negative_correct"] and
                    0 <= result["positive_correct"] <= positives and
                    0 <= result["negative_correct"] <= negatives,
                    "invalid confusion counts")
            require(math.isclose(result["accuracy"], result["correct"]/total,
                                 rel_tol=0,abs_tol=1e-14), "accuracy arithmetic")
            expected = wilson(result["correct"], total)
            require(all(math.isclose(a,b,abs_tol=1e-14,rel_tol=0)
                        for a,b in zip(result["wilson95"], expected)),
                    "Wilson arithmetic")
        b0 = scores["B0_always_same"]
        require(b0["correct"] == positives and
                b0["positive_correct"] == positives and
                b0["negative_correct"] == 0,
                "tampered majority baseline")
    require(real["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"]["correct"]==538
            and real["scores"]["exact_pair_clean_test_999"]["B1_fixed_jaccard"]["correct"]==514,
            "changed original Swedish scores")
    require(real["scores"]["development_500"]["B2_train_logistic"]["correct"]==279,
            "changed development-only validation result")
    require(real["scores"]["original_test_1000_contaminated_diagnostic"]["B2_train_logistic"]["correct"]==539,
            "changed contaminated diagnostic result")
    if source_check:
        for path, digest in BLOBS.items():
            require(git_blob(ROOT / path)==digest,
                    "original frozen source Git blob changed: " + path)
    return mcnemar_always_same_vs_model(
        real["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"])


def check_benchmark(rec: dict):
    require(rec["kind"]=="WSD006_synthetic_context_reuse_component"
            and rec["source_commit"]==FROZEN_SOURCE and
            rec["cpu_affinity"]==[0,1] and
            rec["hash_seed"]=="0", "synthetic component identity")
    require(rec["authored_fictional_pairs"]==128 and
            rec["consumers_per_pair"]==4 and
            rec["rounds"]==9 and
            rec["source_or_real_swedish_quality_claim"] is False,
            "frozen synthetic work grid")
    require(len(rec["timings"])==9, "missing original timing pairs")
    for i, row in enumerate(rec["timings"]):
        expected_order = ("baseline,cold" if i%2==0 else "cold,baseline")
        require(row["pair"]==i and row["order"]==expected_order,
                "incorrect alternating timing order")
        require(all(type(row[n]) is int and row[n]>0
                    for n in ("baseline_ns", "cached_cold_ns", "reused_warm_ns")),
                "invalid original timing")
    old = statistics.median(row["baseline_ns"] for row in rec["timings"])
    cold = statistics.median(row["cached_cold_ns"] for row in rec["timings"])
    warm = statistics.median(row["reused_warm_ns"] for row in rec["timings"])
    require(rec["summary"] == {
        "baseline_ns": old, "source_once_cold_ns": cold,
        "reuse_warm_ns": warm,
        "cold_speedup": old/cold, "warm_speedup_excluding_build": old/warm,
        "cold_regression": cold>old, "warm_regression": warm>old,
    }, "timing arithmetic or regression flag changed")
    return {"speedup_cold":old/cold,"speedup_warm":old/warm}


def audit_original():
    real=read_original(REAL_PATH, REAL_SHA256)
    bench=read_original(BENCH_PATH, BENCH_SHA256)
    contrast=check_real(real)
    timing=check_benchmark(bench)
    return {
        "study":"WSD006",
        "status":"source_pinned_real_pair_baseline_with_limited_accuracy_gain",
        "original_real_receipt_sha256":REAL_SHA256,
        "original_component_receipt_sha256":BENCH_SHA256,
        "source_blobs_checked":len(BLOBS),
        "clean_test_cases":999,
        "accuracy_correct":real["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"]["correct"],
        "accuracy_total":999,
        "paired_baseline_comparison":contrast,
        "component_speedups":timing,
        "negative_and_limit":"paired exact comparison not significant at 5%; no generative tokenizer claim",
    }


if __name__=="__main__":
    print(json.dumps(audit_original(),sort_keys=True))
