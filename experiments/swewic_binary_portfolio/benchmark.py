"""WSD015: original source-frozen binary vote, accuracy and risk comparison.

No publisher text, vocabulary, original model training or network access.
An original WSD014 redacted Boolean receipt is the entire read-only source.
The portfolio receives ONLY opaque case IDs plus three model decisions;
development labels choose among fixed full-coverage alternatives.
Previously viewed test gold cannot be an unseen heldout estimate.
"""

import base64
from collections import Counter
import hashlib
import json
import lzma
import os
from pathlib import Path
import platform

from tokenizer_engine.binary_vote_portfolio import (
    BinaryVote, POLICIES, prepare_binary_votes,
)
from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    compare_binary_evaluations, prepare_binary_evaluation,
)

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
WSD014=ROOT/"experiments/swewic_char_context"
BASE="ed8c88179b95186cfa74e7bd6b097f3282c98e80"
ORIGINAL_TRACES_GIT_BLOB="2e6e4a87ce2de85871582997a40f2d37b862847d"
ORIGINAL_SUMMARY_GIT_BLOB="2022048071fcaddb9196d34906ffa50f41187ffe"
ORIGINAL_TRACE_DEV="358dd3dd537fd397b3009f6e96441c6f4f9b06285878994589f5d148e6ed50cb"
ORIGINAL_TRACE_TEST="5f59ad002a2a5b9b5bb5c6d318cbf90e8aaaef3dc2c96143a326f8ee26c2d17a"
ORIGINAL_PUBLISHER_ZIP="5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1"
ROLES=("word_idf","char_idf","blend_50_50")
NAME_TO_POLICY={
    "word_reference":"first_vote",
    "char_reference":"second_vote",
    "blend_reference":"third_vote",
    "positive_union":"any_true",
    "positive_intersection":"all_true",
    "majority":"majority",
    "unanimous":"unanimous",
    "word_char_agreement":"first_second_agreement",
}
PORTFOLIOS=tuple(NAME_TO_POLICY)
FULL_COVERAGE=("char_reference","word_reference","blend_reference",
               "positive_union","positive_intersection","majority")
CANDIDATES=("majority","positive_union","positive_intersection")
SELECTION_PRIORITY={"majority":3,"positive_union":2,"positive_intersection":1}
FROZEN_DUPLICATE_ID="test:455"
GATE_CORRECT=5
GATE_SAME_TP=10
GATE_FP_ADDITIONAL=10
SOURCE_FILES=(
    "src/tokenizer_engine/binary_vote_portfolio.py",
    "experiments/swewic_binary_portfolio/PROTOCOL_WSD015.md",
    "experiments/swewic_binary_portfolio/benchmark.py",
    "experiments/swewic_char_context/receipt_WSD014_cases.json",
    "experiments/swewic_char_context/receipt_WSD014.json",
)


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def read_original():
    """Only original redacted pairs/decisions, never publisher text."""
    summary=json.loads((WSD014/"receipt_WSD014.json").read_text(encoding="utf-8"))
    traces=json.loads((WSD014/"receipt_WSD014_cases.json").read_text(encoding="utf-8"))
    if (summary.get("study")!="WSD014_train_only_character_context_WiC"
            or summary.get("scope")!="real_publisher_post_existing_test_exploratory_not_independent"
            or summary.get("verified_run_id")!=49471900037
            or summary.get("source_zip_sha256")!=ORIGINAL_PUBLISHER_ZIP
            or traces.get("source_zip_sha256")!=ORIGINAL_PUBLISHER_ZIP
            or summary.get("dev_correct")!={
                "word_idf":273,"char_idf":285,"blend_50_50":282,
            }
            or traces.get("complete_dev_trace_sha256")!=ORIGINAL_TRACE_DEV
            or traces.get("complete_test_trace_sha256")!=ORIGINAL_TRACE_TEST
            or summary.get("complete_dev_trace_sha256")!=ORIGINAL_TRACE_DEV
            or summary.get("complete_test_trace_sha256")!=ORIGINAL_TRACE_TEST):
        raise ValueError("Frozen WSD014 original experiment identity changed")
    for name,n,npositive,digest in (
        ("dev",500,250,ORIGINAL_TRACE_DEV),
        ("test",1000,500,ORIGINAL_TRACE_TEST),
    ):
        rows=traces["complete_"+name+"_trace"]
        if type(rows) is not list or len(rows)!=n or sha(rows)!=digest:
            raise ValueError("Original WSD014 case-level SHA or denominator changed")
        if sum(row["gold_same"] is True for row in rows)!=npositive:
            raise ValueError("Original positive/negative balance changed")
        for i,row in enumerate(rows,1):
            if (type(row) is not dict
                    or set(row)!={"case_id","gold_same","decisions"}
                    or row["case_id"]!=f"{name}:{i}"
                    or type(row["gold_same"]) is not bool
                    or type(row["decisions"]) is not dict
                    or set(row["decisions"])!=set(ROLES)
                    or any(type(v) is not bool
                           for v in row["decisions"].values())):
                raise ValueError("Changed original redacted prediction row")
    return summary,traces


def predict(case_id, original_votes):
    """Gold-blind predictor: no label, source/split or publisher input."""
    if type(original_votes) is not dict or set(original_votes)!=set(ROLES):
        raise ValueError("Exactly three original WSD014 source decisions required")
    prepared=prepare_binary_votes(
        case_id,
        (BinaryVote(role,original_votes[role]) for role in ROLES),
        roles=ROLES,
    )
    outcomes={name:prepared.decide(policy)
              for name,policy in NAME_TO_POLICY.items()}
    return {
        "case_id":case_id,
        "votes":[x.predicted_true for x in prepared.original_votes],
        "vote_source_sha256":prepared.source_sha256,
        "predictions":[outcomes[name].decision for name in PORTFOLIOS],
        "abstention_reasons":[outcomes[name].reason if outcomes[name].abstained
                             else None for name in PORTFOLIOS],
    }


def predictions_for(rows):
    """Explicitly remove labels BEFORE constructing model inputs."""
    result=[]
    for row in rows:
        pure=predict(row["case_id"],row["decisions"])
        result.append({**pure,"gold_same":row["gold_same"]})
    return result


def _score(rows,name):
    index=PORTFOLIOS.index(name)
    n=len(rows)
    if not n:
        raise ValueError("Cannot score empty original case set")
    positive=sum(row["gold_same"] is True for row in rows)
    negative=n-positive
    if not positive or not negative:
        raise ValueError("Full source class denominator must contain both labels")
    tp=tn=fp=fn=abstain_positive=abstain_negative=0
    for row in rows:
        gold=row["gold_same"]
        pred=row["predictions"][index]
        if pred is None:
            if gold:
                abstain_positive+=1
            else:
                abstain_negative+=1
        elif pred is True:
            if gold:tp+=1
            else:fp+=1
        else:
            if gold:fn+=1
            else:tn+=1
    selected=tp+tn+fp+fn
    return {
        "n":n,"positive":positive,"negative":negative,
        "tp":tp,"tn":tn,"fp":fp,"fn":fn,
        "abstain_positive":abstain_positive,
        "abstain_negative":abstain_negative,
        "selected":selected,"abstained":n-selected,
        "correct":tp+tn,"wrong_selected":fp+fn,
        "full_accuracy":(tp+tn)/n,
        "same_recall_full":tp/positive,
        "different_specificity_full":tn/negative,
        "balanced_accuracy_full":(tp/positive+tn/negative)/2,
        "full_coverage":selected/n,
        "same_coverage":(tp+fn)/positive,
        "different_coverage":(tn+fp)/negative,
        "selected_accuracy":(tp+tn)/selected if selected else None,
        "selected_same_recall":tp/(tp+fn) if tp+fn else None,
        "selected_different_specificity":tn/(tn+fp) if tn+fp else None,
    }


def select_dev_only(dev_metrics):
    """Preregistered eligibility; never take TEST label/score as input."""
    if set(dev_metrics)!=set(PORTFOLIOS):
        raise ValueError("Incomplete fixed development portfolio")
    original=dev_metrics["char_reference"]
    if (original["n"]!=500 or original["positive"]!=250
            or original["negative"]!=250 or original["correct"]!=285):
        raise ValueError("Original WSD014 char-IDF DEV baseline not reproduced")
    eligible=[]
    for candidate in CANDIDATES:
        proposed=dev_metrics[candidate]
        if (proposed["n"]!=500 or proposed["selected"]!=500
                or proposed["abstained"]!=0):
            raise ValueError("Only complete-case DEV candidates may be selected")
        if (proposed["correct"]>=original["correct"]+GATE_CORRECT
                and proposed["tp"]>=original["tp"]+GATE_SAME_TP
                and proposed["fp"]<=original["fp"]+GATE_FP_ADDITIONAL):
            eligible.append(candidate)
    chosen=(max(eligible,key=lambda c:(
        dev_metrics[c]["correct"],dev_metrics[c]["tp"],
        -dev_metrics[c]["fp"],SELECTION_PRIORITY[c],
    )) if eligible else "char_reference")
    return {
        "selected":"char_reference" if not eligible else chosen,
        "eligible":sorted(eligible),
        "default_reference":"char_reference",
        "dev_gate_passed":bool(eligible),
        "gate_correct_delta":GATE_CORRECT,
        "gate_same_tp_delta":GATE_SAME_TP,
        "gate_fp_increase_cap":GATE_FP_ADDITIONAL,
        "developer_selected_only":True,
    }


def _paired_clean(rows,selected):
    """Exact jointly selected same-case paired audit; no model refit."""
    if selected not in FULL_COVERAGE:
        raise ValueError("Only full-coverage options receive paired score")
    def snapshot(name):
        idx=PORTFOLIOS.index(name)
        return prepare_binary_evaluation(
            (PairOutcome(row["case_id"],row["gold_same"],row["predictions"][idx])
             for row in rows),"WSD015:original_exact_clean_999",
        )
    result=compare_binary_evaluations(snapshot("char_reference"),
                                      snapshot(selected))
    return {
        "n":result.total,
        "both_correct":result.both_correct,
        "baseline_only_correct":result.first_only_correct,
        "candidate_only_correct":result.second_only_correct,
        "both_wrong":result.both_wrong,
        "net_candidate_correct":result.net_second_minus_first,
        "exact_two_sided_p":result.exact_two_sided_p_float,
        "exact_p_numerator":str(result.exact_two_sided_p.numerator),
        "exact_p_denominator":str(result.exact_two_sided_p.denominator),
    }


def run():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in ("0","123"):
        raise RuntimeError("WSD015 evaluation requires original hash seed 0 or 123")
    source,traces=read_original()
    original_dev=traces["complete_dev_trace"]
    original_test=traces["complete_test_trace"]

    dev=predictions_for(original_dev)
    dev_metrics={policy:_score(dev,policy) for policy in PORTFOLIOS}
    selection=select_dev_only(dev_metrics)

    # Read TEST labels only after the fixed policy was selected on DEV.
    test=predictions_for(original_test)
    clean=tuple(row for row in test if row["case_id"]!=FROZEN_DUPLICATE_ID)
    if len(clean)!=999 or sum(row["gold_same"] for row in clean)!=500:
        raise ValueError("Original exact-pair clean TEST subset was changed")
    metrics={
        "dev":dev_metrics,
        "test_full":{name:_score(test,name) for name in PORTFOLIOS},
        "test_clean":{name:_score(clean,name) for name in PORTFOLIOS},
    }
    for field,correct in (("dev",285),("test_full",570),("test_clean",569)):
        if metrics[field]["char_reference"]["correct"]!=correct:
            raise ValueError("Frozen original WSD014 char-IDF replay changed")
    if (metrics["test_clean"]["word_reference"]["correct"]!=542
            or metrics["test_clean"]["blend_reference"]["correct"]!=555):
        raise ValueError("Original WSD014 clean model baseline changed")

    paired=_paired_clean(clean,selection["selected"])
    all_cases={"dev":dev,"test":test}
    return {
        "study":"WSD015_binary_decision_portfolios",
        "scope":"post_existing_test_exploratory_no_model_refit",
        "source_main":BASE,
        "python":platform.python_version(),"hash_seed":seed,
        "verified_original_WSD014_run":49471900037,
        "original_WSD014_git_blobs":{
            "traces":ORIGINAL_TRACES_GIT_BLOB,
            "summary":ORIGINAL_SUMMARY_GIT_BLOB,
        },
        "original_publisher_zip_sha256":ORIGINAL_PUBLISHER_ZIP,
        "original_dev_trace_sha256":ORIGINAL_TRACE_DEV,
        "original_test_trace_sha256":ORIGINAL_TRACE_TEST,
        "portfolio_roles":list(ROLES),
        "portfolio_name_to_policy":NAME_TO_POLICY,
        "developer_only_selection":selection,
        "all_metrics":metrics,
        "selected_paired_clean":paired,
        "clean_excluded_case_id":FROZEN_DUPLICATE_ID,
        "case_count":{"dev":len(dev),"test_full":len(test),"test_clean":len(clean)},
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCE_FILES
        },
        "complete_predictions":all_cases,
        "complete_predictions_sha256":sha(all_cases),
        "model_promoted":False,
        "limitations":[
            "All 1000 test labels were observed by previous WSD006/WSD014 researchers.",
            "Only original binary model decisions, not continuous scores, lexical meaning labels or publisher texts.",
            "Union/intersection/majority decisions are correlated and have no probability interpretation.",
            "Abstention decreases answer coverage and may not improve selected correctness.",
            "Binary WiC accuracy is not compound, metaphor, idiom or synonym interpretation accuracy.",
        ],
    }


if __name__=="__main__":
    result=run()
    full=result["complete_predictions"]
    # Do NOT flood public CI logs with 1500 case-level records. The
    # compressed full-original ASCII envelope is small, recoverable and
    # integrity-checked; the receipt is not a private source or corpus text.
    compressed=base64.b64encode(
        lzma.compress(canonical(result),preset=9),
    ).decode("ascii")
    print("WSD015_RECEIPT_B64="+compressed,flush=True)
    public={k:v for k,v in result.items() if k!="complete_predictions"}
    public["complete_envelope_bytes"]=len(compressed)
    print("WSD015_SUMMARY_JSON="+canonical(public).decode("utf-8"),flush=True)
    for cohort,metrics in result["all_metrics"].items():
        print(f'{cohort}: n={next(iter(metrics.values()))["n"]}; '
              f'B1 {metrics["char_reference"]["correct"]}; '
              f'OR {metrics["positive_union"]["correct"]}; '
              f'AND {metrics["positive_intersection"]["correct"]}; '
              f'MAJ {metrics["majority"]["correct"]}; '
              f'unanimous coverage {metrics["unanimous"]["selected"]}')
    print("DEV-only original eligible:",result["developer_only_selection"])
