"""Independent WSD015 source/decision auditor, no model re-evaluation.

Audit only redacted original WSD014 Boolean evidence and exact archived
WSD015 portfolios. No publisher source, gold-to-predictor bridge, network
access, model fitting or mutable test-set threshold selection.
"""

import base64
import binascii
from collections import Counter
from fractions import Fraction
import hashlib
import json
import lzma
import math
from pathlib import Path
import subprocess


ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
WSD014=ROOT/"experiments/swewic_char_context"
BASE="ed8c88179b95186cfa74e7bd6b097f3282c98e80"
RUN=49475451395
MEASURED_HEAD="551e83ea0dbb29b8991266d0350516fd7d7eef05"
SOURCE_BLOB_TRACES="2e6e4a87ce2de85871582997a40f2d37b862847d"
SOURCE_BLOB_SUMMARY="2022048071fcaddb9196d34906ffa50f41187ffe"
DEV_SHA="358dd3dd537fd397b3009f6e96441c6f4f9b06285878994589f5d148e6ed50cb"
TEST_SHA="5f59ad002a2a5b9b5bb5c6d318cbf90e8aaaef3dc2c96143a326f8ee26c2d17a"
ORIGINAL_WSD014_SOURCE_SHA="5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1"
ORIGINAL_OUTCOME_SHA="aa96430ad5cbaadb3986b605a4b25c57c3bbbfbdc2a9bcd49f65aa8cc21a14f8"
ROLES=("word_idf","char_idf","blend_50_50")
NAME_POLICY={
    "word_reference":"first_vote",
    "char_reference":"second_vote",
    "blend_reference":"third_vote",
    "positive_union":"any_true",
    "positive_intersection":"all_true",
    "majority":"majority",
    "unanimous":"unanimous",
    "word_char_agreement":"first_second_agreement",
}
POLICIES=tuple(NAME_POLICY)
CANDIDATES=("majority","positive_union","positive_intersection")
SELECTION_PRIORITY={"majority":3,"positive_union":2,"positive_intersection":1}
SOURCE_FILES=(
    "src/tokenizer_engine/binary_vote_portfolio.py",
    "experiments/swewic_binary_portfolio/PROTOCOL_WSD015.md",
    "experiments/swewic_binary_portfolio/benchmark.py",
    "experiments/swewic_char_context/receipt_WSD014_cases.json",
    "experiments/swewic_char_context/receipt_WSD014.json",
)
JOBS={"0":152305829571,"123":152305829233}


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def require(condition,reason):
    if not condition:
        raise ValueError("WSD015 original source audit: "+reason)


def git_blob(commit,path):
    return subprocess.check_output(
        ["git","rev-parse",f"{commit}:{path}"],
        cwd=ROOT,text=True,
    ).strip()


def git_original(commit,path):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def original_wsd014():
    p="experiments/swewic_char_context/receipt_WSD014_cases.json"
    s="experiments/swewic_char_context/receipt_WSD014.json"
    require(git_blob(BASE,p)==SOURCE_BLOB_TRACES,
            "original WSD014 redacted cases Git blob changed")
    require(git_blob(BASE,s)==SOURCE_BLOB_SUMMARY,
            "original WSD014 numeric source Git blob changed")
    require((ROOT/p).read_bytes()==git_original(BASE,p) and
            (ROOT/s).read_bytes()==git_original(BASE,s),
            "original source bytes modified in working checkout")
    d=json.loads((ROOT/p).read_text(encoding="utf-8"))
    summary=json.loads((ROOT/s).read_text(encoding="utf-8"))
    require(summary.get("source_zip_sha256")==ORIGINAL_WSD014_SOURCE_SHA and
            d.get("source_zip_sha256")==ORIGINAL_WSD014_SOURCE_SHA and
            summary.get("verified_run_id")==49471900037 and
            d.get("verified_run_id")==49471900037,
            "source publisher training provenance changed")
    for split,n,pos,digest in (("dev",500,250,DEV_SHA),("test",1000,500,TEST_SHA)):
        rows=d.get("complete_"+split+"_trace")
        require(type(rows) is list and len(rows)==n and sha(rows)==digest,
                "original WSD014 source prediction trace SHA or size changed")
        require(sum(x["gold_same"] is True for x in rows)==pos,
                "original WSD014 class denominator changed")
    return d


def original_portfolio(a,b,c):
    """Independently implement the fixed Boolean truth table."""
    require(type(a) is type(b) is type(c) is bool,
            "invalid original Boolean votes in clean source")
    return (
        a,b,c,
        a or b or c,
        a and b and c,
        int(a)+int(b)+int(c)>=2,
        a if a==b==c else None,
        a if a==b else None,
    )


def score(rows,policy):
    index=POLICIES.index(policy)
    n=len(rows)
    require(n>0,"empty source evaluation view")
    positive=sum(row["gold_same"] for row in rows)
    negative=n-positive
    require(positive>0 and negative>0,"invalid source class distribution")
    tp=tn=fp=fn=abstain_positive=abstain_negative=0
    for row in rows:
        gold=row["gold_same"]
        pred=row["predictions"][index]
        if pred is None:
            if gold:abstain_positive+=1
            else:abstain_negative+=1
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


def dev_selection(metrics):
    require(set(metrics)==set(POLICIES),"missing original DEV policy")
    base=metrics["char_reference"]
    require(base["n"]==500 and base["positive"]==250 and
            base["negative"]==250 and base["correct"]==285,
            "original DEV reference not reproduced")
    eligible=[]
    for name in CANDIDATES:
        m=metrics[name]
        require(m["n"]==500 and m["selected"]==500,
                "selective/abstaining DEV policies ineligible")
        if (m["correct"]>=base["correct"]+5
                and m["tp"]>=base["tp"]+10
                and m["fp"]<=base["fp"]+10):
            eligible.append(name)
    selected=max(eligible,key=lambda c:(
        metrics[c]["correct"],metrics[c]["tp"],
        -metrics[c]["fp"],SELECTION_PRIORITY[c],
    )) if eligible else "char_reference"
    return {
        "selected":selected,
        "eligible":sorted(eligible),
        "default_reference":"char_reference",
        "dev_gate_passed":bool(eligible),
        "gate_correct_delta":5,
        "gate_same_tp_delta":10,
        "gate_fp_increase_cap":10,
        "developer_selected_only":True,
    }


def _paired_clean(rows,selected):
    idx0=POLICIES.index("char_reference")
    idx1=POLICIES.index(selected)
    both_correct=both_wrong=base_only=challenger_only=0
    for row in rows:
        gold=row["gold_same"]
        a=row["predictions"][idx0]
        b=row["predictions"][idx1]
        require(type(a) is type(b) is bool,"DEV-selected policies must fully cover TEST")
        ca=a is gold
        cb=b is gold
        if ca and cb:both_correct+=1
        elif ca:base_only+=1
        elif cb:challenger_only+=1
        else:both_wrong+=1
    discordant=base_only+challenger_only
    numerator=min(
        2*sum(math.comb(discordant,k)
              for k in range(min(base_only,challenger_only)+1)),
        1<<discordant,
    )
    p=Fraction(numerator,1<<discordant)
    return {
        "n":len(rows),"both_correct":both_correct,
        "baseline_only_correct":base_only,
        "candidate_only_correct":challenger_only,
        "both_wrong":both_wrong,
        "net_candidate_correct":challenger_only-base_only,
        "exact_two_sided_p":float(p),
        "exact_p_numerator":str(p.numerator),
        "exact_p_denominator":str(p.denominator),
    }


def _working_blob(path):
    return subprocess.check_output(
        ["git","hash-object",str(path)],cwd=ROOT,text=True,
    ).strip()


def inspect_canonical_wrapper(wrapper,seed):
    """Audit the unique WSD018 family without changing historical WSD015 bytes."""
    require(type(wrapper) is dict and wrapper.get("schema_version")==1 and
            wrapper.get("study")=="WSD018" and
            wrapper.get("historical_original_study_id")==
                "WSD015_binary_decision_portfolios" and
            wrapper.get("canonical_experiment_directory")==
                "experiments/swewic_binary_portfolio" and
            wrapper.get("original_hash_seed")==seed and
            wrapper.get("original_workflow_run")==RUN and
            wrapper.get("original_measured_head")==MEASURED_HEAD and
            wrapper.get("model_promoted") is False and
            wrapper.get("original_receipts_renamed_without_reencoding") is True,
            "canonical WSD018 identifier or historical provenance was forged")
    manifest=HERE/f"original_manifest_WSD015_seed{seed}.json"
    archive=HERE/f"original_WSD015_seed{seed}.json.xz.b64"
    require(wrapper.get("original_numeric_manifest_path")==
                f"experiments/swewic_binary_portfolio/{manifest.name}" and
            wrapper.get("original_lossless_case_archive_path")==
                f"experiments/swewic_binary_portfolio/{archive.name}" and
            wrapper.get("original_numeric_manifest_git_blob")==_working_blob(manifest) and
            wrapper.get("original_lossless_case_archive_git_blob")==_working_blob(archive) and
            wrapper.get("original_1500_predictions_sha256")==ORIGINAL_OUTCOME_SHA and
            wrapper.get("original_development_selected")=="char_reference" and
            wrapper.get("original_dev_gate_passed") is False and
            wrapper.get("original_clean_char_correct")==569 and
            wrapper.get("original_clean_union_correct")==567 and
            wrapper.get("original_clean_same_TP")=={"char":109,"union":130} and
            wrapper.get("original_clean_false_positives")=={"char":39,"union":62} and
            wrapper.get("source_publisher_text_and_private_data_included") is False,
            "canonical WSD018 wrapper does not match exact original raw source receipts")


def read_receipt(seed):
    require(seed in JOBS,"unknown seed")
    manifest=json.loads((HERE/f"original_manifest_WSD015_seed{seed}.json").read_text(
        encoding="utf-8"))
    b64=(HERE/f"original_WSD015_seed{seed}.json.xz.b64").read_text(
        encoding="ascii").strip()
    wrapper=json.loads((HERE/f"receipt_WSD018_seed{seed}.json").read_text(
        encoding="utf-8"))
    inspect_canonical_wrapper(wrapper,seed)
    require(manifest.get("archive_encoding","").startswith("base64 RFC4648") and
            manifest.get("complete_envelope_bytes")==len(b64),
            "compressed complete-original archive envelope mismatch")
    try:
        raw=lzma.decompress(base64.b64decode(b64,validate=True))
        original=json.loads(raw)
    except (ValueError,binascii.Error,lzma.LZMAError,json.JSONDecodeError) as exc:
        raise ValueError("WSD015 original compressed archive invalid") from exc
    require(raw==canonical(original),"noncanonical original source archive JSON")
    require(manifest.get("hash_seed")==seed and original.get("hash_seed")==seed,
            "original seeded source identity was modified")
    require(manifest.get("original_workflow_run")==RUN and
            manifest.get("original_job_id")==JOBS[seed] and
            manifest.get("original_measured_head")==MEASURED_HEAD,
            "original measured source checkout/job changed")
    for field in original:
        if field=="complete_predictions":
            continue
        require(manifest.get(field)==original[field],
                "original numeric manifest differs from complete archive: "+field)
    expected_fields=(set(original)-{"complete_predictions"})|{
        "complete_envelope_bytes","original_measured_head",
        "original_workflow_run","original_job_id",
        "complete_original_archive","archive_encoding",
        "post_existing_test_exploratory_not_blind",
    }
    require(set(manifest)==expected_fields,
            "unrecognized original manifest metadata")
    return manifest,original


def inspect(seed,manifest,payload,*,original_source=None):
    """Audit caller-supplied copies, so tamper tests need not modify Git files."""
    require(seed in JOBS and type(manifest) is dict and type(payload) is dict,
            "invalid independent audit input")
    if original_source is None:
        original_source=original_wsd014()
    require(type(original_source) is dict and
            sha(original_source.get("complete_dev_trace"))==DEV_SHA and
            sha(original_source.get("complete_test_trace"))==TEST_SHA,
            "original immutable WSD014 source trace input changed")
    require(manifest.get("hash_seed")==payload.get("hash_seed")==seed and
            manifest.get("original_workflow_run")==RUN and
            manifest.get("original_job_id")==JOBS[seed] and
            manifest.get("original_measured_head")==MEASURED_HEAD,
            "archival source/job/seed identity changed")
    for field in payload:
        if field!="complete_predictions":
            require(manifest.get(field)==payload[field],
                    "numeric manifest diverges from original full receipt: "+field)
    require(payload.get("study")=="WSD015_binary_decision_portfolios" and
            payload.get("scope")=="post_existing_test_exploratory_no_model_refit" and
            payload.get("source_main")==BASE and
            payload.get("verified_original_WSD014_run")==49471900037 and
            payload.get("original_publisher_zip_sha256")==ORIGINAL_WSD014_SOURCE_SHA and
            payload.get("original_dev_trace_sha256")==DEV_SHA and
            payload.get("original_test_trace_sha256")==TEST_SHA and
            payload.get("original_WSD014_git_blobs")=={
                "traces":SOURCE_BLOB_TRACES,"summary":SOURCE_BLOB_SUMMARY}
            and payload.get("portfolio_roles")==list(ROLES) and
            payload.get("portfolio_name_to_policy")==NAME_POLICY and
            payload.get("model_promoted") is False,
            "WSD015 source, scorer or model-promotion identity changed")
    require(payload.get("complete_predictions_sha256")==ORIGINAL_OUTCOME_SHA,
            "original fixed original-case portfolio SHA pin changed")
    files=payload.get("source_sha256")
    require(type(files) is dict and set(files)==set(SOURCE_FILES),
            "unreviewed or missing source fingerprint files")
    for path in SOURCE_FILES:
        b=git_original(MEASURED_HEAD,path)
        require(files[path]==hashlib.sha256(b).hexdigest(),
                "original exact source Git code/blob digest drift: "+path)
        # Protocol and evaluator were administratively RENAMED/updated
        # only AFTER the first real measurement. The original source
        # remains pinned at MEASURED_HEAD; requiring its CURRENT filename
        # here would misrepresent this source-trace history.
        if path not in (
            "experiments/swewic_binary_portfolio/PROTOCOL_WSD015.md",
            "experiments/swewic_binary_portfolio/benchmark.py",
        ):
            require((ROOT/path).read_bytes()==b,
                    "working original model/source differs from measured input: "+path)
    complete=payload.get("complete_predictions")
    require(type(complete) is dict and set(complete)=={"dev","test"} and
            sha(complete)==ORIGINAL_OUTCOME_SHA,
            "complete 1500 original case-level outcomes modified")
    for split,n in (("dev",500),("test",1000)):
        rows=complete[split]
        source=original_source["complete_"+split+"_trace"]
        require(type(rows) is list and len(rows)==n,
                "full-denominator original predictions missing")
        for a,b in zip(rows,source):
            require(type(a) is dict and set(a)=={
                "case_id","gold_same","votes","vote_source_sha256",
                "predictions","abstention_reasons",
            },"unreviewed original outcome row fields")
            require(a["case_id"]==b["case_id"] and
                    type(a["gold_same"]) is bool and
                    a["gold_same"] is b["gold_same"],
                    "original case ID, order or gold changed")
            votes=tuple(a["votes"])
            require(len(votes)==3 and
                    all(type(x) is bool for x in votes) and
                    votes==tuple(b["decisions"][role] for role in ROLES),
                    "original redacted source model decisions changed")
            evidence=[a["case_id"],[[role,pred] for role,pred in zip(ROLES,votes)]]
            require(a["vote_source_sha256"]==sha(evidence),
                    "original exact source-vote fingerprint drift")
            expected=original_portfolio(*votes)
            require(type(a["predictions"]) is list and
                    tuple(a["predictions"])==expected and
                    len(a["abstention_reasons"])==len(POLICIES),
                    "incorrect, missing or gold-correlated source portfolio votes")
            reasons=[
                ("disagreement" if result is None else None)
                for result in expected
            ]
            require(a["abstention_reasons"]==reasons,
                    "original abstention reason is forged")
    dev=complete["dev"]
    test=complete["test"]
    clean=[r for r in test if r["case_id"]!="test:455"]
    require(len(clean)==999 and sum(x["gold_same"] for x in clean)==500,
            "original WSD014 exact-pair test duplicate exclusion changed")
    metrics={
        "dev":{name:score(dev,name) for name in POLICIES},
        "test_full":{name:score(test,name) for name in POLICIES},
        "test_clean":{name:score(clean,name) for name in POLICIES},
    }
    require(payload.get("all_metrics")==metrics,
            "original class-sliced/coverage scores do not reproduce")
    selection=dev_selection(metrics["dev"])
    require(payload.get("developer_only_selection")==selection,
            "original candidate selected with invalid development evidence")
    paired=_paired_clean(clean,selection["selected"])
    require(payload.get("selected_paired_clean")==paired,
            "original selected paired clean test evidence modified")
    require(payload.get("case_count")=={
        "dev":500,"test_full":1000,"test_clean":999,
    }, "original cohort denominators changed")
    # Keep the original measured adverse results visible: the OR policy
    # gains 21 same-sense TPs but also 23 false positives, and the
    # agreement policy selectively abstains without improving precision.
    reference=metrics["test_clean"]["char_reference"]
    union=metrics["test_clean"]["positive_union"]
    unanimous=metrics["test_clean"]["unanimous"]
    require(reference["correct"]==569 and reference["tp"]==109 and
            reference["tn"]==460 and reference["fp"]==39 and
            union["correct"]==567 and union["tp"]==130 and
            union["fp"]==62 and
            unanimous["selected"]==906 and
            unanimous["correct"]==509 and
            selection["selected"]=="char_reference" and
            selection["dev_gate_passed"] is False,
            "original negative/error trade-off or DEV-only admission was retuned")
    return {
        "seed":seed,"measured_head":MEASURED_HEAD,
        "source_case_n":1500,"test_clean_n":999,
        "development_gate_passed":selection["dev_gate_passed"],
        "default_policy":selection["selected"],
        "original_char_correct":reference["correct"],
        "union_correct":union["correct"],
        "original_char_same_tp":reference["tp"],
        "union_same_tp":union["tp"],
        "original_char_false_positive":reference["fp"],
        "union_false_positive":union["fp"],
        "unanimous_selected":unanimous["selected"],
        "full_outcomes_sha256":ORIGINAL_OUTCOME_SHA,
    }


def audit(seed):
    manifest,payload=read_receipt(seed)
    return inspect(seed,manifest,payload)


if __name__=="__main__":
    reports=[audit(seed) for seed in JOBS]
    require({k:v for k,v in reports[0].items() if k!="seed"}==
            {k:v for k,v in reports[1].items() if k!="seed"},
            "seeded complete source predictions disagree")
    print(json.dumps({"original_seed_reports":reports,"audited":True},
                     indent=2,sort_keys=True))
