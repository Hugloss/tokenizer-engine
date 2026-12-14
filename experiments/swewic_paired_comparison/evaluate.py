"""WSD007: post hoc, exact-source same-case comparison of frozen WSD006 results.

The same publisher ZIP is read once by the reviewed WSD005/6 source gate.
Both original WSD006 protocols, model implementations and raw receipts are
untouched. No new feature selection, test threshold tuning or source text
retention is performed. Original source rows and model weights are ephemeral.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform

from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    prepare_binary_evaluation, compare_binary_evaluations,
)
from experiments.swewic_context_baselines.evaluate import (
    source_splits_once, CLEAN_IDS_SHA256, ROUTER_IDS_SHA256,
)
from experiments.swewic_context_baselines.audit import check_real as audit_first_frozen_real
from experiments.swewic_context_baselines.model import (
    prepare_pair_observations, fit_train_and_select_dev,
    three_baseline_predictions, evaluate_cohort,
)
from experiments.swewic_prediction.audit_receipt import (
    RECEIPT as OTHER_RECEIPT, audit_receipt as audit_other_receipt,
)
from experiments.swewic_evaluation.inspect_publisher_zip import (
    ZIP_SHA256, acquire_public_zip,
)

ROOT = Path(__file__).resolve().parents[2]
FIRST_RECEIPT = ROOT / "experiments/swewic_context_baselines/receipt_WSD006.json"
MODEL_SHA = "7dda619dd0dce38723c48e3c89f58b4d62ce7c7090c251a922a268b509d13d9e"
FIRST_RECEIPT_SHA256 = "e8653301b3ee265e0b72b3a3333901101d2d2d6d08a847cd97fc22e0d718d811"
SECOND_RECEIPT_GIT_BLOB = "48853d8ce9e9c8472708f6a50b03a8f39e4b9593"


def _sha(data: bytes):
    return hashlib.sha256(data).hexdigest()


def _git_blob(path: Path):
    original=Path(path).read_bytes()
    return hashlib.sha1(b"blob "+str(len(original)).encode()+b"\x00"+original).hexdigest()


def read_verified_original():
    raw=FIRST_RECEIPT.read_bytes()
    if _sha(raw)!=FIRST_RECEIPT_SHA256:
        raise ValueError("first frozen WSD006 source receipt changed")
    if _git_blob(OTHER_RECEIPT)!=SECOND_RECEIPT_GIT_BLOB:
        raise ValueError("second frozen WSD006 receipt Git blob changed")
    first = json.loads(raw)
    audit_first_frozen_real(first, source_check=True)  # verifies original 8 Git blobs and scores
    if audit_other_receipt() is not True:
        raise ValueError("second WSD006 original per-case audit failed")
    return first, json.loads(OTHER_RECEIPT.read_text(encoding="utf-8"))


def compute(original_zip: bytes) -> dict:
    if not hasattr(os,"sched_getaffinity") or len(os.sched_getaffinity(0))!=2:
        raise RuntimeError("two CPU affinity cores required")
    if os.environ.get("PYTHONHASHSEED")!="0":
        raise RuntimeError("frozen hashseed 0 required")
    first_receipt,second_receipt=read_verified_original()
    splits, source = source_splits_once(original_zip)
    train = prepare_pair_observations(splits["train"])
    dev = prepare_pair_observations(splits["dev"])
    model = fit_train_and_select_dev(train,dev)
    if (model.model_sha256!=MODEL_SHA or
            model.dev_threshold!=first_receipt["selected_threshold_dev_only"] or
            model.dev_selected_correct!=279 or
            train.feature_sha256!=first_receipt["train_features_sha256"] or
            dev.feature_sha256!=first_receipt["development_features_sha256"]):
        raise ValueError("original frozen first-WSD006 train/dev model parity failed")
    dev_predictions=three_baseline_predictions(model,dev)
    original_dev=evaluate_cohort(dev,dev_predictions,dev.case_ids)
    # The original JSON stores arrays; in-memory Wilson interval pairs are tuples.
    # Compare canonical JSON-compatible values without altering any numeric score.
    if json.loads(json.dumps(original_dev, allow_nan=False))!=first_receipt["scores"]["development_500"]:
        raise ValueError("original development only model score changed")
    # Test not parsed or prepared until the model and cutoff are fixed.
    test = prepare_pair_observations(splits["test"])
    if test.feature_sha256!=first_receipt["test_features_sha256"]:
        raise ValueError("frozen test contextual feature identity changed")
    preds=three_baseline_predictions(model,test)
    views={
        "original_test_1000_contaminated_diagnostic":tuple(test.case_ids),
        "exact_pair_clean_test_999":tuple(source.clean_test_case_ids),
        "router_eligible_clean_test_997":
            tuple(source.router_eligible_clean_test_case_ids),
    }
    for cohort,ids in views.items():
        if json.loads(json.dumps(evaluate_cohort(test,preds,ids),allow_nan=False))!=first_receipt["scores"][cohort]:
            raise ValueError("original first WSD006 real score view changed: "+cohort)
    clean=views["exact_pair_clean_test_999"]
    if len(clean)!=999 or len(set(clean))!=999:
        raise ValueError("unexpected clean cohort denominator")
    test_positions={case_id:i for i,case_id in enumerate(test.case_ids)}
    old_rows=second_receipt["original"]["test_trace"]
    if len(old_rows)!=1000 or len({row["case_id"] for row in old_rows})!=1000:
        raise ValueError("second original source receipt lost per-case rows")
    indexed_other={row["case_id"]:row for row in old_rows}
    for case_id in clean:
        source_row=indexed_other.get(case_id)
        if source_row is None or (
                type(source_row["gold_same"]) is not bool or
                source_row["gold_same"] is not test.labels[test_positions[case_id]] or
                type(source_row["decisions"]["window_cosine"]) is not bool):
            raise ValueError("original WSD006 case ID, gold or decision mismatch")
    left=prepare_binary_evaluation((
        PairOutcome(case_id, test.labels[test_positions[case_id]],
                    preds["B2_train_logistic"][test_positions[case_id]])
        for case_id in clean),
        "swewic_2.0_pinned_zip_"+ZIP_SHA256+"_clean_"+CLEAN_IDS_SHA256)
    right=prepare_binary_evaluation((
        PairOutcome(case_id, indexed_other[case_id]["gold_same"],
                    indexed_other[case_id]["decisions"]["window_cosine"])
        for case_id in clean),
        left.scope)
    result=compare_binary_evaluations(left,right)
    if (result.total!=999 or result.both_selected!=999 or
            result.first_correct_total!=538 or
            result.second_correct_total!=542 or
            result.first_only_correct+result.second_only_correct>999):
        raise ValueError("paired results inconsistent with frozen original cohorts")
    if (result.both_correct+result.first_only_correct+
            result.second_only_correct+result.both_wrong !=999):
        raise ValueError("joint correctness table does not conserve all cases")
    # A separate independent arithmetic expression verifies the public API.
    manual_left=manual_right=0
    for case_id in clean:
        i=test_positions[case_id]
        gold=test.labels[i]
        p0=preds["B2_train_logistic"][i]
        p1=indexed_other[case_id]["decisions"]["window_cosine"]
        manual_left+=int(p0==gold and p1!=gold)
        manual_right+=int(p1==gold and p0!=gold)
    if (manual_left,manual_right)!=(result.first_only_correct,result.second_only_correct):
        raise AssertionError("independent same-case paired audit failed")
    ratio=result.exact_two_sided_p
    return {
        "study":"WSD007",
        "scope":"post_hoc_exploratory_two_already_frozen_wsd006_models",
        "publisher":"Gerlof Bouma / Språkbanken SweWiC 2.0 DOI 10.23695/cxtk-xe95",
        "original_data_rights":"CC BY-SA 4.0 full train/dev/test",
        "zip_sha256":ZIP_SHA256,
        "clean_case_ids_sha256":CLEAN_IDS_SHA256,
        "router_clean_case_ids_sha256":ROUTER_IDS_SHA256,
        "baseline_first":"experiments/swewic_context_baselines/receipt_WSD006.json",
        "baseline_first_sha256":FIRST_RECEIPT_SHA256,
        "baseline_first_frozen_model_sha256":MODEL_SHA,
        "baseline_second":"experiments/swewic_prediction/receipt_WSD006.json",
        "baseline_second_git_blob":_git_blob(OTHER_RECEIPT),
        "gold_sha256":result.first_gold_sha256,
        "first_binary_decision_sha256":result.first_decision_sha256,
        "second_binary_decision_sha256":result.second_decision_sha256,
        "all_original_clean_cases":result.total,
        "joint_selected":result.both_selected,
        "first_only_selected":result.first_only_selected,
        "second_only_selected":result.second_only_selected,
        "both_abstained":result.both_abstained,
        "both_correct":result.both_correct,
        "both_wrong":result.both_wrong,
        "first_only_correct":result.first_only_correct,
        "second_only_correct":result.second_only_correct,
        "first_correct_total":result.first_correct_total,
        "second_correct_total":result.second_correct_total,
        "net_second_minus_first":result.net_second_minus_first,
        "exact_two_sided_p_numerator":str(ratio.numerator),
        "exact_two_sided_p_denominator":str(ratio.denominator),
        "exact_two_sided_p_float":result.exact_two_sided_p_float,
        "python":platform.python_version(),
        "cpu_affinity":sorted(os.sched_getaffinity(0)),
        "hash_seed":os.environ["PYTHONHASHSEED"],
        "new_model_fits_for_selection":0,
        "refit_purely_to_reproduce_first_frozen_train_only_model":True,
        "new_test_threshold_tuning":False,
        "publisher_original_sentences_or_weights_committed":False,
        "cross_study_superiority_promoted":False,
    }


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    source=cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--download",action="store_true")
    source.add_argument("--zip",type=Path)
    cli.add_argument("--output",required=True,type=Path)
    args=cli.parse_args()
    if args.output.exists():
        cli.error("original result receipt exists; refusing overwrite")
    data=acquire_public_zip() if args.download else args.zip.read_bytes()
    result=compute(data)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as file:
        json.dump(result,file,ensure_ascii=False,sort_keys=True,
                  separators=(",",":"),allow_nan=False)
        file.write("\n")
    # Output aggregated same-case correctness only; never original sentence,
    # publisher metadata, gold row IDs, weights or individual predictions.
    print(json.dumps({"first_only_correct":result["first_only_correct"],
                      "second_only_correct":result["second_only_correct"],
                      "first_total":result["first_correct_total"],
                      "second_total":result["second_correct_total"],
                      "same_case_exploratory_p":result["exact_two_sided_p_float"],
                      "new_model_selection":False},sort_keys=True))


if __name__=="__main__":
    main()
