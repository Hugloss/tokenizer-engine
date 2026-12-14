"""Independent offline WSD006 real-data receipt audit, without raw text.

Checks original source/code pins, fitting hashes, 1,500 complete case IDs,
source label counts, per-case logistic threshold decisions, abstention rules,
all original and exact-pair-clean accuracy and confusion metrics, intervals
and exact paired tests. The 997-case router-eligible subset additionally
requires WSD005's full source replay to recover its pair membership.
"""

import hashlib
import json
import math
from pathlib import Path
import statistics

from experiments.swewic_evaluation.audit_receipt import audit_receipt as audit_wsd005_receipt


ROOT = Path(__file__).resolve().parents[2]
RECEIPT = Path(__file__).with_name("receipt_WSD006.json")
EXPECTED_RECEIPT_BLOB = "48853d8ce9e9c8472708f6a50b03a8f39e4b9593"
NAMES = ("majority", "same_surface", "window_cosine",
         "logistic", "logistic_selective")


def _git_blob(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def _close(a, b):
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-13)


def _wilson(k, n):
    if n == 0:
        return None
    z = 1.959963984540054
    p = k/n
    z2 = z*z
    center = (p+z2/(2*n))/(1+z2/n)
    half = z*math.sqrt(p*(1-p)/n + z2/(4*n*n))/(1+z2/n)
    return [max(0., center-half), min(1., center+half)]


def _metrics_from_rows(rows, name):
    n = len(rows)
    selected = [(r["gold_same"], r["decisions"][name])
                for r in rows if r["decisions"][name] is not None]
    tp = sum(g is True and p is True for g,p in selected)
    tn = sum(g is False and p is False for g,p in selected)
    fp = sum(g is False and p is True for g,p in selected)
    fn = sum(g is True and p is False for g,p in selected)
    k = tp+tn
    return {
        "total": n, "selected": len(selected),
        "abstained": n-len(selected), "correct": k, "errors": fp+fn,
        "coverage": len(selected)/n, "correct_overall": k/n,
        "selected_accuracy": k/len(selected) if selected else None,
        "positive": sum(r["gold_same"] for r in rows),
        "negative": sum(not r["gold_same"] for r in rows),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "selected_accuracy_wilson95": _wilson(k,len(selected)),
    }


def _check_metrics(rows, reported, name):
    expected = _metrics_from_rows(rows, name)
    require(set(reported) == set(expected), "unknown metric inventory")
    for key, value in expected.items():
        seen = reported[key]
        if isinstance(value, list):
            require(isinstance(seen, list) and len(seen)==2 and
                    all(_close(a,b) for a,b in zip(seen,value)),
                    name+" interval mismatch")
        elif value is None:
            require(seen is None, name+" abstain metric mismatch")
        elif isinstance(value, float):
            require(type(seen) in (float,int) and _close(value,seen),
                    name+" metric "+key)
        else:
            require(value == seen and type(value) is type(seen),
                    name+" metric "+key)


def _binomial_p(n, k):
    if n == 0:
        return 1.
    current = 0.5**n
    total = current
    for i in range(1, k+1):
        current *= (n-i+1)/i
        total += current
    return min(1., 2*total)


def audit_data(receipt, *, check_source=True):
    require(receipt["kind"] == "WSD006_real_swedish_WiC_heldout",
            "receipt kind")
    provenance = receipt["provenance"]
    require(provenance["tests_passed"] == 34 and
            provenance["python"].startswith("3.11."), "verification")
    require("CC BY-SA 4.0" in provenance["license"], "licensing")
    if check_source:
        for path, key in (
            ("experiments/swewic_prediction/baselines.py", "baseline"),
            ("experiments/swewic_prediction/run_real.py", "evaluator"),
            ("experiments/swewic_prediction/test_baselines.py", "tests"),
            ("experiments/swewic_prediction/PROTOCOL_WSD006.md", "protocol"),
        ):
            require(_git_blob(ROOT / path) == receipt["code_blob_sha"][key],
                    "source identity: "+path)
        require(audit_wsd005_receipt(), "original WSD005 source receipt")
    d = receipt["original"]
    require(d["experiment"] == "WSD006_real_swedish_WiC_fixed_baselines",
            "experiment")
    require(d["source_zip_sha256"] ==
            "5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1",
            "source ZIP")
    require(len(d["cpu_affinity"]) == 2 and
            len(set(d["cpu_affinity"])) == 2, "two CPU cores")
    fit = dict(d["fit"])
    claimed = fit.pop("frozen_fit_sha256")
    recomputed = hashlib.sha256(json.dumps(
        fit,sort_keys=True,separators=(",",":"),allow_nan=False
    ).encode("utf-8")).hexdigest()
    require(claimed == recomputed and
            fit["training_cases"] == 4486 and
            fit["training_occurrences"] == 8972 and
            fit["train_source_sha256"] ==
            "d1fc3bcf3444d57132a11d12c065d23eb890c4cae1f3bdc241f533dbc3063ea7" and
            fit["epochs"] == 250 and fit["learning_rate"] == .8 and
            fit["l2"] == .01 and len(fit["model_weights"]) == 8,
            "fit/source parameter identity")
    require(fit["selective_margin"] is None and
            fit["selective_dev_selected"] == 0, "unsupported selective risk")
    require(fit["cosine_cutoff"] == .05 and fit["logistic_cutoff"] == .45,
            "dev-only cutoff identity")
    require(d["source_members_sha256"]["test"] ==
            "48bad7e8309b62b78597514e31fa18c58b43834d0a709585fcf5d726299fd6e1",
            "source test SHA")
    for split, count, positive in (("dev",500,250),("test",1000,500)):
        rows = d[split+"_trace"]
        require(len(rows) == count and
                [r["case_id"] for r in rows] ==
                [f"{split}:{i}" for i in range(1,count+1)],
                "missing or reordered source case")
        require(all(type(r["gold_same"]) is bool for r in rows),
                "malformed source gold label")
        require(sum(r["gold_same"] for r in rows) == positive,
                "source gold label balance")
        for r in rows:
            require(type(r["gold_same"]) is bool and
                    isinstance(r["probability"],float) and
                    math.isfinite(r["probability"]) and
                    0<=r["probability"]<=1 and
                    set(r["decisions"]) == set(NAMES),
                    "malformed per-case prediction")
            p, choice = r["probability"], r["decisions"]
            require(choice["majority"] is False, "constant baseline")
            require(type(choice["same_surface"]) is bool and
                    type(choice["window_cosine"]) is bool,
                    "model output is not binary")
            require(choice["logistic"] is (p >= fit["logistic_cutoff"]),
                    "learned threshold disagreement")
            require(choice["logistic_selective"] is None,
                    "selective baseline fabricated non-abstention")
        if split == "dev":
            for name in NAMES:
                _check_metrics(rows, d["dev_metrics"][name], name)
    full = d["test_trace"]
    clean = [r for r in full if r["case_id"] != "test:455"]
    require(len(clean) == 999 and sum(r["gold_same"] for r in clean)==500,
            "qualified exact-pair-clean set")
    for name in NAMES:
        _check_metrics(full, d["test_views"]["full_test"][name], name)
        _check_metrics(clean, d["test_views"]["clean_test"][name], name)
        router = d["test_views"]["clean_router_test"][name]
        require(router["total"] == 997 and router["positive"] == 500 and
                router["negative"] == 497 and router["abstained"] <= 997 and
                router["selected"]+router["abstained"] == 997 and
                router["correct"]+router["errors"] == router["selected"],
                "router-qualified model accounting")
    compared = receipt["paired_exact_exploratory"]
    for key,a,b in (
        ("cosine_vs_majority","window_cosine","majority"),
        ("cosine_vs_logistic","window_cosine","logistic"),
        ("logistic_vs_surface","logistic","same_surface"),
    ):
        one=two=0
        for r in clean:
            ac = r["decisions"][a] is r["gold_same"]
            bc = r["decisions"][b] is r["gold_same"]
            if ac and not bc:
                one+=1
            if bc and not ac:
                two+=1
        obs=compared[key]
        require(one==obs["a_correct_b_wrong"] and
                two==obs["b_correct_a_wrong"] and
                _close(_binomial_p(one+two,min(one,two)),
                       obs["two_sided_exact_p"]), "paired benchmark mismatch")
    return True


def audit_receipt(path=RECEIPT):
    require(_git_blob(path)==EXPECTED_RECEIPT_BLOB,
            "frozen receipt byte identity")
    return audit_data(json.loads(Path(path).read_text(encoding="utf-8")))


if __name__ == "__main__":
    assert audit_receipt()
    print("WSD006_AUDIT_OK=1500 real prediction records; no silently dropped failures")
