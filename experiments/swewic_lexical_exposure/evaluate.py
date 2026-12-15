"""WSD019 — Original SweWiC focus-form exposure and fixed model error strata.

One original source ZIP acquisition and one read/parse per JSONL member.
No training/refitting, new thresholds, model selection or raw publisher
sentences in committed results. Uses already-frozen WSD014 predictions.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

from experiments.swewic_context_baselines.evaluate import source_splits_once
from experiments.swewic_evaluation import inspect_publisher_zip as publisher
from experiments.swewic_prediction.run_real import pin_two_cores
from experiments.swewic_char_context.audit import audit as audit_wsd014
from experiments.swewic_lexical_exposure.exposure import (
    ExactSurfaceIndex, EXPOSURES,
)


ROOT = Path(__file__).resolve().parents[2]
OLD_SUMMARY = ROOT / "experiments/swewic_char_context/receipt_WSD014.json"
OLD_TRACES = ROOT / "experiments/swewic_char_context/receipt_WSD014_cases.json"
MODEL_NAMES = ("word_idf", "char_idf", "blend_50_50")
CLEAN_EXCLUDED = "test:455"
MIN_STRATUM_N = 30
MIN_STRATUM_LABEL = 10
SOURCE_PATHS = (
    "experiments/swewic_lexical_exposure/PROTOCOL_WSD019.md",
    "experiments/swewic_lexical_exposure/exposure.py",
    "experiments/swewic_lexical_exposure/evaluate.py",
    "experiments/swewic_context_baselines/evaluate.py",
    "experiments/swewic_char_context/audit.py",
)
RECEIPT_SCOPE = "original_publisher_exposure_post_existing_test_descriptive"


def digest(value: object) -> str:
    return sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _validate_original_trace(original_splits, old) -> None:
    if (type(old) is not dict
            or old.get("source_zip_sha256") != publisher.ZIP_SHA256):
        raise ValueError("unapproved old WSD014 source trace")
    for name in ("dev", "test"):
        source = original_splits[name]
        rows = old.get("complete_" + name + "_trace")
        if type(rows) is not list or len(rows) != source.size:
            raise ValueError("old original source/score trace count differs")
        for a,b in zip(source.cases, rows, strict=True):
            if (a.case_id != b["case_id"]
                    or a.gold_same is not b["gold_same"]
                    or type(b.get("decisions")) is not dict
                    or set(b["decisions"]) != set(MODEL_NAMES)
                    or any(type(v) is not bool for v in b["decisions"].values())):
                raise ValueError("source-anchored old gold or decisions changed")


def _confusion(rows, name: str):
    n = len(rows)
    tp = sum(x["gold_same"] and x["decisions"][name] for x in rows)
    tn = sum(not x["gold_same"] and not x["decisions"][name] for x in rows)
    fp = sum(not x["gold_same"] and x["decisions"][name] for x in rows)
    fn = sum(x["gold_same"] and not x["decisions"][name] for x in rows)
    same,different = tp+fn,tn+fp
    return {
        "n":n,"same":same,"different":different,
        "tp":tp,"tn":tn,"fp":fp,"fn":fn,
        "correct":tp+tn,
        "accuracy":(tp+tn)/n if n else None,
        "balanced_accuracy":(tp/same+tn/different)/2
            if same and different else None,
        "same_recall":tp/same if same else None,
        "different_recall":tn/different if different else None,
    }


def _paired(rows):
    both=word_only=char_only=neither=0
    for x in rows:
        gold=x["gold_same"]
        w=x["decisions"]["word_idf"] is gold
        c=x["decisions"]["char_idf"] is gold
        if w and c: both+=1
        elif w: word_only+=1
        elif c: char_only+=1
        else: neither+=1
    if both+word_only+char_only+neither != len(rows):
        raise AssertionError("case-level paired accounting violated")
    return {
        "n":len(rows), "both_correct":both,
        "word_only_correct":word_only,
        "char_only_correct":char_only,
        "both_wrong":neither,
        "char_minus_word_correct":char_only-word_only,
    }


def summarize(rows):
    """Descriptive original fixed-WSD014 outcomes, not a model selection."""
    if type(rows) not in (tuple,list):
        raise TypeError("summarize requires materialized original cases")
    n=len(rows)
    gold_same=sum(x["gold_same"] for x in rows)
    supported = n >= MIN_STRATUM_N and min(gold_same, n-gold_same) >= MIN_STRATUM_LABEL
    return {
        "n":n,"same":gold_same,"different":n-gold_same,
        "sufficient_descriptive_support":supported,
        "models":{name:_confusion(rows,name) for name in MODEL_NAMES},
        "paired_char_vs_word":_paired(rows),
    }


def _group(rows, field, choices):
    groups={choice:[] for choice in choices}
    for x in rows:
        key=x[field]
        if key not in groups:
            raise ValueError("original source exposure flag not in fixed cohorts")
        groups[key].append(x)
    result={str(k).lower() if type(k) is bool else k:summarize(v)
            for k,v in groups.items()}
    if sum(x["n"] for x in result.values()) != len(rows):
        raise AssertionError("original source rows disappeared during stratification")
    return result


def _decorated_rows(source_splits, old, train_index, dev_index):
    evidence={}
    for cohort in ("dev","test"):
        out=[]
        for case,observed in zip(
            source_splits[cohort].cases,old["complete_"+cohort+"_trace"],strict=True
        ):
            flags=train_index.describe(
                case,dev_index=dev_index if cohort=="test" else None,
            )
            # Publicly retained Boolean flags only; no source word strings,
            # tokens, word hashes, document hashes or publisher metadata.
            out.append({
                "case_id":case.case_id,
                "train_exposure":flags.train_exposure,
                "within_pair_same_surface":flags.within_pair_same_surface,
                "router_both_compatible":flags.router_both_compatible,
                "dev_any_seen":flags.dev_any_seen,
            })
        evidence[cohort]=out
    return evidence


def _joined(flags, old):
    output=[]
    for a,b in zip(flags,old,strict=True):
        if a["case_id"] != b["case_id"]:
            raise ValueError("new exposure rows and WSD014 original IDs disagree")
        output.append({
            **a,
            "gold_same":b["gold_same"],
            "decisions":b["decisions"],
        })
    return tuple(output)


def score_original(splits,audit,old,evidence):
    """All full/clean/router original source views and exact word exposure."""
    for name in ("dev","test"):
        if (len(evidence[name]) != splits[name].size
                or len(old["complete_"+name+"_trace"]) != splits[name].size):
            raise ValueError("all original publisher cases required")
    dev=_joined(evidence["dev"],old["complete_dev_trace"])
    test=_joined(evidence["test"],old["complete_test_trace"])
    clean_ids=set(audit.clean_test_case_ids)
    router_ids=set(audit.router_eligible_clean_test_case_ids)
    clean=tuple(x for x in test if x["case_id"] in clean_ids)
    router=tuple(x for x in test if x["case_id"] in router_ids)
    if (len(dev),len(test),len(clean),len(router))!=(500,1000,999,997):
        raise ValueError("original source/clean/router denominators changed")
    if any(x["case_id"]==CLEAN_EXCLUDED for x in clean):
        raise ValueError("known exact dev/test duplicate entered clean view")
    if set(x["case_id"] for x in router)!=set(
        x["case_id"] for x in clean if x["router_both_compatible"]
    ):
        raise ValueError("redacted router flag and publisher source audit disagree")
    scorecards={
        "dev_all":summarize(dev),
        "test_full":summarize(test),
        "test_primary_clean":summarize(clean),
        "test_router_clean":summarize(router),
        "dev_by_train_exposure":_group(dev,"train_exposure",EXPOSURES),
        "test_clean_by_train_exposure":_group(clean,"train_exposure",EXPOSURES),
        "test_clean_by_within_pair_same_surface":_group(
            clean,"within_pair_same_surface",(True,False)),
        "test_clean_by_dev_any_seen":_group(clean,"dev_any_seen",(True,False)),
    }
    if (scorecards["dev_all"]["models"]["word_idf"]["correct"]!=273
            or scorecards["dev_all"]["models"]["char_idf"]["correct"]!=285
            or scorecards["test_primary_clean"]["models"]["word_idf"]["correct"]!=542
            or scorecards["test_primary_clean"]["models"]["char_idf"]["correct"]!=569
            or scorecards["test_primary_clean"]["models"]["blend_50_50"]["correct"]!=555):
        raise ValueError("original WSD014 headline numbers did not replay")
    return scorecards


def analyze(original_zip,*,source_commit):
    if (type(source_commit) is not str or len(source_commit)!=40
            or any(c not in "0123456789abcdef" for c in source_commit)):
        raise ValueError("exact original measured Git source required")
    cores=pin_two_cores()
    splits,source_audit=source_splits_once(original_zip)
    # Frozen old redacted Boolean predictions, not a model refit.
    old_summary=json.loads(OLD_SUMMARY.read_text(encoding="utf-8"))
    old=json.loads(OLD_TRACES.read_text(encoding="utf-8"))
    audited=audit_wsd014(old_summary,old)
    if audited["baseline_clean_correct"]!=542 or audited["char_clean_correct"]!=569:
        raise ValueError("original WSD014 independent source audit changed")
    _validate_original_trace(splits,old)
    train_index=ExactSurfaceIndex(splits["train"],required_split="train")
    dev_index=ExactSurfaceIndex(splits["dev"],required_split="dev")
    evidence=_decorated_rows(splits,old,train_index,dev_index)
    summaries=score_original(splits,source_audit,old,evidence)
    return {
        "study":"WSD019",
        "scope":RECEIPT_SCOPE,
        "source_commit":source_commit,
        "source_zip_sha256":publisher.ZIP_SHA256,
        "source_members_sha256":dict(publisher.MEMBER_SHA256),
        "old_WSD014_traces_sha256":{
            kind:old["complete_"+kind+"_trace_sha256"] for kind in ("dev","test")},
        "cpu_affinity":list(cores),
        "python":platform.python_version(),
        "hash_seed":os.environ.get("PYTHONHASHSEED"),
        "original_source_counts":{name:splits[name].size
                                  for name in ("train","dev","test")},
        "train_focus_forms_count":train_index.forms_count,
        "dev_focus_forms_count":dev_index.forms_count,
        "train_focus_forms_exported":False,
        "per_word_hashes_exported":False,
        "model_fit_or_selection":False,
        "new_threshold_chosen":False,
        "publisher_text_committed":False,
        "original_source_read_passes_per_member":1,
        "known_dev_test_exact_pair_duplicate":("dev:4","test:455"),
        "case_flags_sha256":digest(evidence),
        "case_flags":evidence,
        "scorecards":summaries,
        "scorecards_sha256":digest(summaries),
        "original_source_sha256":{
            path:sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS},
        "limitations":[
            "prior WSD006/WSD007/WSD014/WSD015/WSD018 original TEST already observed",
            "lexical exposure means exact NFC+casefolded surface, NOT normalized lemma/sense",
            "original public ZIP case texts were processed ephemerally and never archived",
            "no new model training, no changed original prediction, no independent unseen TEST",
            "subset counts are descriptive and not a model selection or generalization estimate",
        ],
    }


def main():
    parser=argparse.ArgumentParser(description="WSD019 one original publisher surface overlap and error audit")
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if (args.output.exists() or not args.output.parent.is_dir()
            or os.environ.get("PYTHONHASHSEED")!="0"):
        parser.error("WSD019 requires one original hashseed 0 receipt and an unused path")
    original=publisher.acquire_public_zip()  # One original download only.
    report=analyze(original,source_commit=args.source_commit)
    output=json.dumps(report,ensure_ascii=False,sort_keys=True,
                      indent=2,allow_nan=False)+"\n"
    args.output.write_text(output,encoding="utf-8")
    print("WSD019_ORIGINAL_SHA256",sha256(output.encode("utf-8")).hexdigest())
    print("WSD019_ORIGINAL_JSON_START")
    print(output,end="")
    print("WSD019_ORIGINAL_JSON_END")


if __name__=="__main__":
    main()
