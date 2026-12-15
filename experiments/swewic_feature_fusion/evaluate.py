"""WSD016: one DEV-only real SweWiC train-fitted fusion experiment.

Read the original pinned publisher ZIP, but parse **only TRAIN and DEV**
member JSONL. The TEST member remains unopened and unscored. Public
receipts contain no original publisher sentences, focus words or weights.

This is retrospective exploratory development analysis; the Swedish
DEV source was already inspected by historical WSD006/WSD014 studies.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import argparse
import json
import math
import os
from pathlib import Path
import platform
import zipfile

from experiments.swewic_evaluation import inspect_publisher_zip as publisher
from experiments.swewic_evaluation.source_preflight import (
    PUBLISHER_COUNTS, ReadSplit, read_jsonl,
)
from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, fit_logistic,
)
from experiments.swewic_prediction.run_real import pin_two_cores
from experiments.swewic_char_context.model import CharContextCompiler
from experiments.swewic_feature_fusion.model import (
    FEATURE_ORDER, fit_train_only, pair_features,
)


DEV_SPLIT_SALT = "WSD016-dev-calibration-v1|"
GRID = tuple(round(i * .05, 2) for i in range(5, 16))
CANDIDATES = ("word_logit_fixed_050", "char_cosine_fixed_005", "fused_logit")
MIN_CLASS_SUPPORT = 100
PINNED_ZIP_BYTES = 601758
EXPECTED_TRAIN_DEV_COUNTS = (4486, 500)
RECALL_GATE = .40
SPECIFICITY_GATE = .60
BALANCED_GAIN_GATE = .02


def load_train_dev_only(raw: bytes) -> dict[str, ReadSplit]:
    """Verify whole original publisher ZIP; NEVER read/parse TEST member."""
    if (type(raw) is not bytes
            or len(raw) != PINNED_ZIP_BYTES
            or len(raw) > publisher.MAX_ZIP_BYTES
            or sha256(raw).hexdigest() != publisher.ZIP_SHA256):
        raise ValueError("unapproved original SweWiC archive bytes")
    with zipfile.ZipFile(BytesIO(raw), "r") as archive:
        manifest = archive.infolist()
        expected = set(publisher.MEMBERS.values()) | {
            publisher.DOCUMENT, "swewic/",
        }
        paths = [entry.filename for entry in manifest]
        if (len(paths) != len(expected)
                or set(paths) != expected
                or len(paths) != len(set(paths))
                or any(entry.flag_bits & 0x1
                       or ".." in entry.filename.split("/")
                       or entry.filename.startswith("/")
                       or "\\" in entry.filename for entry in manifest)
                or any(
                    archive.getinfo(path).file_size != publisher.EXPECTED_BYTES[kind]
                    for kind,path in publisher.MEMBERS.items()
                )
                or archive.getinfo(
                    publisher.DOCUMENT).file_size != publisher.EXPECTED_DOC_BYTES):
            raise ValueError("original SweWiC archive manifest changed")
        # No archive.read(test), get test context, or original test label.
        splits = {}
        for name in ("train", "dev"):
            content = archive.read(publisher.MEMBERS[name])
            if (len(content) != publisher.EXPECTED_BYTES[name]
                    or sha256(content).hexdigest()
                    != publisher.MEMBER_SHA256[name]):
                raise ValueError("train/dev published source bytes changed")
            splits[name] = read_jsonl(
                content, split=name,
                expected_sha256=publisher.MEMBER_SHA256[name],
                expected_count=PUBLISHER_COUNTS[name][0],
            )
    if set(splits) != {"train", "dev"} or (
        splits["train"].size, splits["dev"].size
    ) != EXPECTED_TRAIN_DEV_COUNTS:
        raise AssertionError("train/dev source counts changed")
    return splits


def dev_partition(dev: ReadSplit) -> tuple[tuple[int,...],tuple[int,...]]:
    """SHA-only 60/40 source ID cohorts, NEVER label/feature-driven."""
    if not isinstance(dev, ReadSplit) or dev.name != "dev" or dev.size != 500:
        raise ValueError("need complete 500 original development cases")
    selection, audit = [], []
    seen = set()
    for i, pair in enumerate(dev.cases):
        if pair.case_id in seen or not pair.case_id.startswith("dev:"):
            raise ValueError("duplicate or unknown DEV source ID")
        seen.add(pair.case_id)
        h = int.from_bytes(sha256(
            (DEV_SPLIT_SALT + pair.case_id).encode("utf-8")
        ).digest()[:8], "big")
        (selection if h < (60 * (1<<64)) // 100 else audit).append(i)
    for indices in (selection, audit):
        if (sum(dev.cases[i].gold_same for i in indices) < MIN_CLASS_SUPPORT
                or sum(not dev.cases[i].gold_same for i in indices)
                < MIN_CLASS_SUPPORT):
            raise ValueError("frozen development partition has insufficient class support")
    if len(selection) + len(audit) != 500:
        raise AssertionError("development source IDs lost")
    return tuple(selection),tuple(audit)


def metrics(cases, decisions: tuple[bool,...]) -> dict:
    """Full binary confusion, accuracy and calibrated safety diagnostics."""
    if len(cases) != len(decisions) or not cases:
        raise ValueError("complete original case/decision denominator required")
    if any(type(x) is not bool for x in decisions):
        raise ValueError("decisions must be explicit original Booleans")
    tp = sum(p and case.gold_same for p,case in zip(decisions,cases))
    tn = sum(not p and not case.gold_same for p,case in zip(decisions,cases))
    fp = sum(p and not case.gold_same for p,case in zip(decisions,cases))
    fn = sum(not p and case.gold_same for p,case in zip(decisions,cases))
    same, different = tp+fn, tn+fp
    if not same or not different:
        raise ValueError("both original labels required for balanced metrics")
    if tp + tn + fp + fn != len(cases):
        raise AssertionError("source observations dropped")
    return {
        "n":len(cases),"same":same,"different":different,
        "tp":tp,"tn":tn,"fp":fp,"fn":fn,
        "correct":tp+tn,
        "accuracy":(tp+tn)/len(cases),
        "recall_same":tp/same,"recall_different":tn/different,
        "balanced_accuracy":(tp/same+tn/different)/2,
        "same_precision":tp/(tp+fp) if tp+fp else None,
        "same_f1":(2*tp)/(2*tp+fp+fn) if 2*tp+fp+fn else 0.,
    }


def select_fused_cutoff(
    calibration_cases, fused_scores: tuple[float,...]
) -> tuple[float, tuple[dict,...]]:
    """One frozen 11-value grid on SELECTION cases only."""
    if (len(calibration_cases) != len(fused_scores) or not calibration_cases
            or any(type(x) not in (int,float) or not math.isfinite(x)
                   or not 0 <= x <= 1 for x in fused_scores)):
        raise ValueError("calibration source/score drift")
    trials = []
    for threshold in GRID:
        predictions = tuple(score >= threshold for score in fused_scores)
        row = metrics(calibration_cases, predictions)
        trials.append({"cutoff":threshold,**row})
    best = max(trials, key=lambda row: (
        row["balanced_accuracy"],row["recall_different"],row["cutoff"]))
    return best["cutoff"],tuple(trials)


def _identity(rows) -> str:
    return sha256(json.dumps(
        rows,sort_keys=True,ensure_ascii=False,
        separators=(",", ":"),allow_nan=False,
    ).encode("utf-8")).hexdigest()


def compare_corrections(cases,left,right) -> dict:
    if len(cases)!=len(left) or len(cases)!=len(right):
        raise ValueError("cannot compare different original cohorts")
    correction = sum(
        p != case.gold_same and q == case.gold_same
        for case,p,q in zip(cases,left,right))
    harmful = sum(
        p == case.gold_same and q != case.gold_same
        for case,p,q in zip(cases,left,right))
    return {
        "candidate_only_correct":correction,
        "baseline_only_correct":harmful,
        "net_candidate_gain":correction-harmful,
    }


def evaluate_dev_only(raw_zip: bytes) -> dict:
    cores = pin_two_cores()
    splits = load_train_dev_only(raw_zip)
    train,dev=splits["train"],splits["dev"]
    select_idx,audit_idx=dev_partition(dev)
    words = ContextFeatureCompiler(train)
    chars = CharContextCompiler(train,words)
    word_model = fit_logistic(train,words)
    fusion_model = fit_train_only(train,words,chars)

    rows = []
    for item in dev.cases:
        vec = pair_features(item,words,chars)
        old_score=word_model.predict_proba(vec[:-1])
        new_score=fusion_model.predict_proba(vec)
        rows.append({
            "case_id":item.case_id,
            "gold_same":item.gold_same,
            "word_probability":old_score,
            "char_cosine":vec[-1],
            "fusion_probability":new_score,
        })
    char_choices=tuple(row["char_cosine"] >= .05 for row in rows)
    # Exact historical WSD014 original DEV replay; fail if source methods drift.
    if sum(pred == case.gold_same for pred,case in zip(char_choices,dev.cases)) != 285:
        raise ValueError("WSD014 source-pinned development char baseline drift")
    selcases=tuple(dev.cases[i] for i in select_idx)
    audcases=tuple(dev.cases[i] for i in audit_idx)
    threshold,selection_grid=select_fused_cutoff(
        selcases, tuple(rows[i]["fusion_probability"] for i in select_idx))
    choices = {
        "word_logit_fixed_050":tuple(row["word_probability"] >= .5 for row in rows),
        "char_cosine_fixed_005":char_choices,
        "fused_logit":tuple(row["fusion_probability"] >= threshold for row in rows),
    }
    def score_view(indices):
        cases=tuple(dev.cases[i] for i in indices)
        decisions={
            key:tuple(pred[i] for i in indices)
            for key,pred in choices.items()
        }
        return {
            "metrics":{key:metrics(cases,vals) for key,vals in decisions.items()},
            "paired": {
                key:compare_corrections(
                    cases,decisions[key],decisions["fused_logit"])
                for key in ("word_logit_fixed_050","char_cosine_fixed_005")
            },
        }
    selection_view=score_view(select_idx)
    audit_view=score_view(audit_idx)
    full_view=score_view(tuple(range(dev.size)))
    fused=audit_view["metrics"]["fused_logit"]
    control=max(
        audit_view["metrics"][name]["balanced_accuracy"]
        for name in ("word_logit_fixed_050","char_cosine_fixed_005")
    )
    gates={
        "same_recall_at_least_040":fused["recall_same"] >= RECALL_GATE,
        "different_recall_at_least_060":
            fused["recall_different"] >= SPECIFICITY_GATE,
        "balanced_accuracy_plus_002_over_stronger_control":
            fused["balanced_accuracy"] >= control + BALANCED_GAIN_GATE,
    }
    all_cases = []
    selected = set(select_idx)
    for i,(case,row) in enumerate(zip(dev.cases,rows,strict=True)):
        all_cases.append({
            "case_id":case.case_id,"gold_same":case.gold_same,
            "cohort":"selection" if i in selected else "audit",
            "word_probability":row["word_probability"],
            "char_cosine":row["char_cosine"],
            "fusion_probability":row["fusion_probability"],
            "decisions":{name:pred[i] for name,pred in choices.items()},
        })
    root = Path(__file__).resolve().parents[2]
    source_paths=(
        "experiments/swewic_feature_fusion/model.py",
        "experiments/swewic_feature_fusion/evaluate.py",
        "experiments/swewic_feature_fusion/PROTOCOL_WSD016.md",
        "experiments/swewic_prediction/baselines.py",
        "experiments/swewic_char_context/model.py",
    )
    return {
        "study":"WSD016","type":"real_Swedish_train_only_DEV_only_exploratory",
        "source_zip_sha256":publisher.ZIP_SHA256,
        "source_member_sha256":{
            k:publisher.MEMBER_SHA256[k] for k in ("train","dev")},
        "test_jsonl_member_read":False,"test_labels_scored":False,
        "train_cases":train.size,"development_cases":dev.size,
        "cpu_affinity":list(cores),"python":platform.python_version(),
        "hashseed":os.environ.get("PYTHONHASHSEED"),
        "train_source_sha256":train.source_sha256,
        "word_feature_inventory_sha256":words.feature_inventory_sha256,
        "character_feature_inventory_sha256":chars.feature_inventory_sha256,
        "fusion_train_fit_sha256_without_weights":fusion_model.fit_sha256,
        "word_train_fit_sha256_without_weights":_identity([
            word_model.train_source_sha256,
            word_model.feature_inventory_sha256,
            word_model.weights,
        ]),
        "training_configuration":{
            "features":FEATURE_ORDER,
            "epochs":250,"learning_rate":.8,"l2":.01,
            "frozen_dev_salt":DEV_SPLIT_SALT,
            "threshold_grid":GRID,"source_member_names":["train","dev"],
        },
        "selection_cases":len(select_idx),
        "audit_cases":len(audit_idx),
        "selection_source_ids_sha256":_identity(
            [dev.cases[i].case_id for i in select_idx]),
        "audit_source_ids_sha256":_identity(
            [dev.cases[i].case_id for i in audit_idx]),
        "selected_fused_threshold":threshold,
        "calibration_grid":selection_grid,
        "selection":selection_view,
        "audit":audit_view,
        "full_dev":full_view,
        "audit_admission_gates":gates,
        "audit_gate_all_passed":all(gates.values()),
        "dev_case_trace_sha256":_identity(all_cases),
        "dev_case_trace":all_cases,
        "pub_text_or_trained_weights_committed":False,
        "real_original_test_executed":False,
        "model_promoted":False,
        "limitations":[
            "prior WSD006/WSD014 exposed DEV and TEST labels; this is exploratory development validation",
            "selection/audit DEV partition is not an independent blind publisher cohort",
            "trained only with 4486 Wiktionary-source pairs; validation SALDO-source domain shifted",
            "no publisher TEST JSONL member read or scored in WSD016",
            "binary WiC label is not per-occurrence lexical sense or Swedish compound meaning",
            "negative classification/spec/recall and all completed scores preserved",
        ],
        "source_sha256":{path:sha256((root/path).read_bytes()).hexdigest()
                         for path in source_paths},
    }


def main():
    parser=argparse.ArgumentParser(description="WSD016 one train-only/DEV-only Swedish source audit")
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if (args.output.exists() or not args.output.parent.is_dir()
            or len(args.source_commit)!=40
            or any(c not in "0123456789abcdef"
                   for c in args.source_commit)):
        parser.error("original WSD016 receipt requires a new output and exact source SHA")
    if os.environ.get("PYTHONHASHSEED")!="0":
        parser.error("one original WSD016 source run requires hash seed 0")
    # Explicit public source network acquisition, NEVER TEST member parsing.
    raw=publisher.acquire_public_zip()
    result=evaluate_dev_only(raw)
    result["measured_source_commit"]=args.source_commit
    output=json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False,
                      allow_nan=False)+"\n"
    args.output.write_text(output,encoding="utf-8")
    print("WSD016_ORIGINAL_SHA256",sha256(output.encode("utf-8")).hexdigest())
    print("WSD016_ORIGINAL_JSON_START")
    print(output,end="")
    print("WSD016_ORIGINAL_JSON_END")


if __name__=="__main__":
    main()
