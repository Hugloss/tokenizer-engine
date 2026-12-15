"""WSD016 independent SOURCE-PINNED DEV-only negative result auditor.

This auditor uses only WSD016's original 500 numerical DEV observations,
never the publisher ZIP, original sentences, TEST data or model weights.
All threshold selection, confusion counts, class-balanced accuracy,
paired corrections and preregistered failure gates are independently
recomputed without importing the measured new scoring implementation.
"""
from hashlib import sha1,sha256
import json
import math
from pathlib import Path


ROOT=Path(__file__).resolve().parents[2]
ORIGINAL_SHA256="cd88d507dbd085748c18902f3f071dce053e91a508abd1969068f7093a5c6bb5"
MEASURED_CHECKOUT="6ffb54cb4422ff5e040ba69347b3656105f8c0b5"
PREREGISTERED="c2b5c4558d0b725f2da0a45096e83fc554257ee1"
ORIGINAL_ZIP="5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1"
ORIGINAL_MEMBERS={
  "train":"d1fc3bcf3444d57132a11d12c065d23eb890c4cae1f3bdc241f533dbc3063ea7",
  "dev":"42c7bf8deee24c2aa806fc40d5054a8d47d6fc9b5a73a8331d8f1ac7e356b9e7",
}
SOURCE_GIT_BLOBS={
    "experiments/swewic_feature_fusion/model.py": "285d6e35d454b7262fc80bb0d09c23447d07dbac",
    "experiments/swewic_feature_fusion/evaluate.py": "f90cd4ad779edd46c0b4cbe850d332f2d8b0e975",
    "experiments/swewic_feature_fusion/test_model.py": "0604a686e3a046bec31a93f4d8aabc3b5f46fa5b",
    "experiments/swewic_feature_fusion/PROTOCOL_WSD016.md": "84a713628c598f3b57734cdbe80927613481c436",
    "experiments/swewic_prediction/baselines.py": "9e13bb7914098aaf3ba158c2c344572986984538",
    "experiments/swewic_char_context/model.py": "c1762610d4afbc07d2de8b09511058a93320145b",
    "experiments/swewic_evaluation/inspect_publisher_zip.py": "4f469048112f644d124ac138b3b34e12a398cc1b",
    "experiments/swewic_evaluation/source_preflight.py": "163ef189ea41b1d33f803621d86252fe9533e4dd"
}
SOURCE_SHA256={
    "experiments/swewic_char_context/model.py": "ffad1122cde08b5be6a2c7fea7ad298b2c9a33c956a782931d298a7c4effe0b5",
    "experiments/swewic_feature_fusion/PROTOCOL_WSD016.md": "0da8437af850cd89b9fed735567ef1b969a0dfcbf48ee77fb0978bff6eb04825",
    "experiments/swewic_feature_fusion/evaluate.py": "bc333e38ce24ba5d20b495026b53fb8eb746dd8d3d981f35f05537c1ca5ac061",
    "experiments/swewic_feature_fusion/model.py": "b8eaed099eeb06f26307ce38d26d9f61fe35df5e6ea0197a36d31b6f348124cb",
    "experiments/swewic_prediction/baselines.py": "677b4cec9778ce686fd32512e4e58763af2d46a144044fcb0b2d593c63f9a790"
}
SALT="WSD016-dev-calibration-v1|"
GRID=tuple(round(i*.05,2) for i in range(5,16))
NAMES=("word_logit_fixed_050","char_cosine_fixed_005","fused_logit")
THRESHOLD_CONTROLS={"word_logit_fixed_050":.5,"char_cosine_fixed_005":.05}
ADMISSION={"recall_same":.40,"recall_different":.60,"minimum_balanced_gain":.02}


def require(ok,message):
    if not ok:
        raise ValueError("WSD016 evidence: "+message)


def original_bytes(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,
                       indent=2,allow_nan=False)+"\n").encode("utf-8")


def value_sha(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
                             separators=(",",":"),allow_nan=False)
                  .encode("utf-8")).hexdigest()


def blob_digest(raw):
    return sha1(b"blob "+str(len(raw)).encode("ascii")+b"\x00"+raw).hexdigest()


def validate_original_source_files():
    for path,blob in SOURCE_GIT_BLOBS.items():
        require(blob_digest((ROOT/path).read_bytes())==blob,
                "original Git source changed: "+path)
    for path,checksum in SOURCE_SHA256.items():
        require(sha256((ROOT/path).read_bytes()).hexdigest()==checksum,
                "original file source SHA drift: "+path)


def _confusion(rows, choices):
    require(len(rows)==len(choices) and bool(rows),
            "complete DEV score cardinality")
    tp=tn=fp=fn=0
    for row,pred in zip(rows,choices,strict=True):
        require(type(row) is dict and type(row.get("gold_same")) is bool,
                "true source Boolean label required")
        require(type(pred) is bool,"explicit prediction Boolean required")
        gold=row["gold_same"]
        if pred:
            if gold:tp+=1
            else:fp+=1
        else:
            if gold:fn+=1
            else:tn+=1
    same,different=tp+fn,tn+fp
    require(same>0 and different>0,"both classes required")
    total=len(rows)
    return {
        "n":total,"same":same,"different":different,
        "tp":tp,"tn":tn,"fp":fp,"fn":fn,
        "correct":tp+tn,"accuracy":(tp+tn)/total,
        "recall_same":tp/same,
        "recall_different":tn/different,
        "balanced_accuracy":(tp/same+tn/different)/2,
        "same_precision":tp/(tp+fp) if tp+fp else None,
        "same_f1":(2*tp)/(2*tp+fp+fn) if 2*tp+fp+fn else 0.,
    }


def _paired(rows,baseline,new):
    require(len(rows)==len(baseline)==len(new),"paired source size")
    return {
        "candidate_only_correct":sum(
            a!=row["gold_same"] and b==row["gold_same"]
            for row,a,b in zip(rows,baseline,new,strict=True)),
        "baseline_only_correct":sum(
            a==row["gold_same"] and b!=row["gold_same"]
            for row,a,b in zip(rows,baseline,new,strict=True)),
        "net_candidate_gain":sum(
            int(b==row["gold_same"])-int(a==row["gold_same"])
            for row,a,b in zip(rows,baseline,new,strict=True)),
    }


def _independent_bucket(identifier):
    return "selection" if int.from_bytes(
        sha256((SALT+identifier).encode("utf-8")).digest()[:8],"big"
    ) < (60*(1<<64))//100 else "audit"


def audit_data(value,*,strict_original=True,source_check=False):
    require(type(value) is dict,"complete original JSON object required")
    if strict_original:
        require(sha256(original_bytes(value)).hexdigest()==ORIGINAL_SHA256,
                "original complete receipt digest drift")
    require(value.get("study")=="WSD016","study identity")
    require(value.get("type")=="real_Swedish_train_only_DEV_only_exploratory",
            "source scope/interpretation")
    require(value.get("measured_source_commit")==MEASURED_CHECKOUT,
            "original measured source checkout")
    require(value.get("train_cases")==4486 and
            value.get("development_cases")==500,
            "original publisher train/DEV denominator")
    require(value.get("source_zip_sha256")==ORIGINAL_ZIP
            and value.get("source_member_sha256")==ORIGINAL_MEMBERS,
            "original publisher ZIP/member source identity")
    require(value.get("test_jsonl_member_read") is False
            and value.get("test_labels_scored") is False
            and value.get("real_original_test_executed") is False,
            "TEST source must remain unopened/unscored")
    require(value.get("pub_text_or_trained_weights_committed") is False
            and value.get("model_promoted") is False,
            "no publisher/model promotion")
    require(value.get("hashseed")=="0" and
            value.get("cpu_affinity")==[0,1] and value.get("python")=="3.11.18",
            "frozen original Python/two-core execution")
    cfg=value.get("training_configuration")
    require(type(cfg) is dict
            and cfg.get("features")==[
              "same_surface","window_cosine","unigram_jaccard",
              "same_prev_word","same_next_word",
              "window_left_overlap","window_right_overlap",
              "train_only_char_idf_cosine"]
            and cfg.get("epochs")==250
            and cfg.get("learning_rate")==.8 and cfg.get("l2")==.01
            and cfg.get("frozen_dev_salt")==SALT
            and cfg.get("threshold_grid")==list(GRID)
            and cfg.get("source_member_names")==["train","dev"],
            "frozen train-only feature/method/source gate")
    require(value.get("source_sha256")==SOURCE_SHA256,
            "exact original implementation identities")
    for field in ("train_source_sha256","word_feature_inventory_sha256",
                  "character_feature_inventory_sha256",
                  "fusion_train_fit_sha256_without_weights",
                  "word_train_fit_sha256_without_weights"):
        checksum=value.get(field)
        require(type(checksum) is str and len(checksum)==64
                and all(c in "0123456789abcdef" for c in checksum),
                "hashed trained evidence identity: "+field)
    require(value["train_source_sha256"]==ORIGINAL_MEMBERS["train"],
            "train-only source member used by fitted models")
    if source_check:
        validate_original_source_files()
    rows=value.get("dev_case_trace")
    require(type(rows) is list and len(rows)==500,
            "every original DEV prediction must be retained")
    require(value.get("dev_case_trace_sha256")==value_sha(rows),
            "complete original DEV original numeric trace altered")
    index={"selection":[],"audit":[]}
    for i,row in enumerate(rows,1):
        require(type(row) is dict and set(row)=={
            "case_id","gold_same","cohort","word_probability",
            "char_cosine","fusion_probability","decisions",
        },"no original text/source metadata and complete score fields")
        identifier=f"dev:{i}"
        require(row["case_id"]==identifier and
                type(row["gold_same"]) is bool,
                "original deterministic DEV case ID or gold type changed")
        expected_bucket=_independent_bucket(identifier)
        require(row["cohort"]==expected_bucket,"frozen source split altered")
        index[expected_bucket].append(row)
        predicted=row["decisions"]
        require(type(predicted) is dict and set(predicted)==set(NAMES),
                "three complete source-bound decisions required")
        for field in ("word_probability","char_cosine","fusion_probability"):
            score=row[field]
            require(type(score) is float and math.isfinite(score)
                    and 0 <= score <= 1,
                    "invalid original numeric score: "+field)
        require(all(type(v) is bool for v in predicted.values()),
                "original Boolean predictions required")
        require(predicted["word_logit_fixed_050"]==
                (row["word_probability"]>=.5),
                "frozen original word threshold changed")
        require(predicted["char_cosine_fixed_005"]==
                (row["char_cosine"]>=.05),
                "frozen original character threshold changed")
    for kind in ("selection","audit"):
        source=index[kind]
        require(sum(x["gold_same"] for x in source)>=100 and
                sum(not x["gold_same"] for x in source)>=100,
                "min original DEV class support lost")
        require(value.get(kind+"_cases")==len(source),
                "selection/audit size altered")
        require(value.get(kind+"_source_ids_sha256")==value_sha(
            [x["case_id"] for x in source]),
            "frozen partition source IDs changed")
    trials=[]
    for threshold in GRID:
        scores=_confusion(index["selection"],tuple(
            x["fusion_probability"]>=threshold for x in index["selection"]))
        trials.append({"cutoff":threshold,**scores})
    require(value.get("calibration_grid")==trials,
            "all 11 original selected-grid confusions required")
    chosen=max(trials,key=lambda item:(
        item["balanced_accuracy"],item["recall_different"],
        item["cutoff"]))["cutoff"]
    require(value.get("selected_fused_threshold")==chosen,
            "selected threshold was changed after DEV calibration")
    for row in rows:
        require(row["decisions"]["fused_logit"]==
                (row["fusion_probability"]>=chosen),
                "new trained model DEV decision changed")
    def score_view(source):
        choices={name:tuple(x["decisions"][name] for x in source)
                 for name in NAMES}
        return {
            "metrics":{name:_confusion(source,choices[name]) for name in NAMES},
            "paired":{name:_paired(source,choices[name],choices["fused_logit"])
                      for name in THRESHOLD_CONTROLS},
        }
    selection_view=score_view(index["selection"])
    audit_view=score_view(index["audit"])
    full_dev=score_view(rows)
    require(value.get("selection")==selection_view
            and value.get("audit")==audit_view
            and value.get("full_dev")==full_dev,
            "original selection/audit/full DEV metrics changed")
    require(full_dev["metrics"]["char_cosine_fixed_005"]["correct"]==285,
            "historical WSD014 original DEV char/word source baseline drift")
    fusion=audit_view["metrics"]["fused_logit"]
    control=max(audit_view["metrics"][name]["balanced_accuracy"]
                for name in THRESHOLD_CONTROLS)
    gates={
        "same_recall_at_least_040":fusion["recall_same"]>=.40,
        "different_recall_at_least_060":
            fusion["recall_different"]>=.60,
        "balanced_accuracy_plus_002_over_stronger_control":
            fusion["balanced_accuracy"]>=control+.02,
    }
    require(value.get("audit_admission_gates")==gates
            and value.get("audit_gate_all_passed") is False
            and all(gates.values()) is False,
            "negative development-model admission not preserved")
    require(gates=={
        "same_recall_at_least_040":True,
        "different_recall_at_least_060":True,
        "balanced_accuracy_plus_002_over_stronger_control":False,
    },"historical positive-recall/negative-balance tradeoff changed")
    require(value.get("limitations") and type(value["limitations"]) is list,
            "experimental source caveats omitted")
    return {
        "DEV_rows":500,
        "calibration":len(index["selection"]),
        "audit":len(index["audit"]),
        "all_11_thresholds":len(GRID),
        "passed_original_git_blobs":source_check,
        "original_full_bytes_sha_checked":strict_original,
        "train_only_no_TEST_read":True,
        "corrected_same_recall":fusion["recall_same"],
        "char_baseline_balanced":audit_view["metrics"]["char_cosine_fixed_005"][
            "balanced_accuracy"],
        "fused_balanced":fusion["balanced_accuracy"],
        "gate_passed":False,
        "model_promoted":False,
    }


def audit_file(path=None,*,source_check=False):
    source=Path(path) if path is not None else (
        ROOT/"experiments/swewic_feature_fusion/receipt_WSD016.json")
    raw=source.read_bytes()
    require(sha256(raw).hexdigest()==ORIGINAL_SHA256,
            "archived original bytes were edited")
    return audit_data(json.loads(raw),strict_original=True,
                      source_check=source_check)


if __name__=="__main__":
    print(audit_file(source_check=True))
