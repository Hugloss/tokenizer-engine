"""Independently audit all original WSD012 unchanged-rule transfer outcomes.

Checks original Git source identities, all public BENCH046 case IDs, every
prediction and unfiltered abstention, original byte positions and metrics.
Never calls WSD010 predict_one or fits/tunes rules. This public challenge
was available during development; this is NOT blinded heldout accuracy.
"""

from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from benchmarks.context_challenges.benchmark import load_cases, score
from tokenizer_engine.sense_fusion import find_mentions


ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
HEAD="903bcc99a01bfa7a0b1a844db4ea3e1b44cfcf31"
BASE_MAIN="0d3d5d1ca82889bdb7565187cb80e87f3dd347c0"
BENCH_BLOB="b9c96cd03bb62bb39bfebcc0175d7f2f40ac361f"
RULE_BLOB="332f1a6a5b7baab97dc0df3d71d65db1d531dc88"
BENCH_SHA="b04f1cd46d093b477fd011eb671a17fc2a082790514bac9c41380ba4299a4794"
RULE_SHA="e228e7d6cba224b42b19eac40b580f6c3a6ba3d2603dd8bb7aa3c6fbef9c0778"
PREDICTION_SHA="1295006c0433184f2e9de6592c8bd712d06ed414a0fe953d371ddea654ea7f3c"
SOURCES=(
    "benchmarks/context_challenges/benchmark.py",
    "benchmarks/context_challenges/cases.jsonl",
    "experiments/anchored_cue_evidence/rules_050.json",
    "src/tokenizer_engine/contextual_cues.py",
    "src/tokenizer_engine/sense_router.py",
    "experiments/wsd010_public_transfer/benchmark.py",
)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def git_original(path):
    return subprocess.check_output(["git","show",f"{HEAD}:{path}"],cwd=ROOT)


def git_blob(path):
    return subprocess.check_output(
        ["git","rev-parse",f"{HEAD}:{path}"],cwd=ROOT,text=True,
    ).strip()


def inspect(receipt):
    if (type(receipt) is not dict or receipt.get("study")!="WSD012"
            or receipt.get("scope")!="nonblind_preexisting_public_stress_no_retraining"
            or receipt.get("hash_seed") not in ("0","123")
            or receipt.get("source_main_before_experiment")!=BASE_MAIN
            or receipt.get("original_bench046_git_blob")!=BENCH_BLOB
            or receipt.get("original_wsd010_rules_git_blob")!=RULE_BLOB
            or type(receipt.get("python")) is not str
            or not receipt["python"].startswith("3.11.")):
        raise ValueError("Original WSD012 study/seed/source identity changed")
    hashes=receipt.get("source_sha256")
    if type(hashes) is not dict or set(hashes)!=set(SOURCES):
        raise ValueError("Incomplete original Git source inventory")
    for path in SOURCES:
        exact=git_original(path)
        if hashes[path]!=hashlib.sha256(exact).hexdigest():
            raise ValueError(f"{path}: exact timed Git source SHA changed")
    if (git_blob("benchmarks/context_challenges/cases.jsonl")!=BENCH_BLOB
            or git_blob("experiments/anchored_cue_evidence/rules_050.json")!=RULE_BLOB):
        raise ValueError("Original source blob identity changed")

    gold_bytes=(ROOT/"benchmarks/context_challenges/cases.jsonl").read_bytes()
    rules_bytes=(ROOT/"experiments/anchored_cue_evidence/rules_050.json").read_bytes()
    if (gold_bytes!=git_original("benchmarks/context_challenges/cases.jsonl")
            or rules_bytes!=git_original("experiments/anchored_cue_evidence/rules_050.json")
            or hashlib.sha256(gold_bytes).hexdigest()!=BENCH_SHA
            or hashlib.sha256(rules_bytes).hexdigest()!=RULE_SHA
            or receipt.get("case_source_sha256")!=BENCH_SHA
            or receipt.get("rule_source_sha256")!=RULE_SHA):
        raise ValueError("Original public challenge or unchanged cue source mismatch")
    with (ROOT/"benchmarks/context_challenges/cases.jsonl").open(encoding="utf-8") as source:
        cases=load_cases(source)
    raw_rules=json.loads(rules_bytes)["rules"]
    grouped={}
    for rule in raw_rules:
        grouped.setdefault(rule["focus"].casefold(),set()).add(rule["sense_id"])
    supported={case["id"] for case in cases if case["focus"].casefold() in grouped}
    if (len(cases)!=56 or len(supported)!=14
            or receipt.get("all_cases")!=56
            or receipt.get("supported_cases")!=14
            or receipt.get("unsupported_cases")!=42):
        raise ValueError("Original complete source denominator changed")
    raw=receipt.get("all_original_predictions")
    if type(raw) is not list or len(raw)!=56:
        raise ValueError("Original unfiltered public predictions missing")
    if receipt.get("full_prediction_sha256")!=sha(raw) or sha(raw)!=PREDICTION_SHA:
        raise ValueError("Original complete individual prediction SHA pin changed")

    preds={}
    allowed_reasons={"unsupported_focus","selected","no_evidence",
                     "low_support","conflicting_evidence","too_few_sources"}
    for row,case in zip(raw,cases):
        if (type(row) is not dict or set(row)!={
                "id","focus","supported","predicted_sense","reason",
                "source_sha256","start","end","byte_start","byte_end",
                "matched_cue_families","original_gold_sense","gold_correct"}
                or row["id"]!=case["id"] or row["focus"]!=case["focus"]
                or row["original_gold_sense"]!=case["gold_sense"]
                or type(row["gold_correct"]) is not bool
                or row["gold_correct"]!=(row["predicted_sense"]==case["gold_sense"])):
            raise ValueError("Original case ID/gold source or raw outcome changed")
        text=case["text"]
        matches=find_mentions(text,case["focus"])
        if case["occurrence"]>=len(matches):
            raise ValueError("Original focus occurrence missing from source")
        mention=matches[case["occurrence"]]
        if (row["start"]!=mention.start or row["end"]!=mention.end
                or row["byte_start"]!=len(text[:mention.start].encode("utf-8"))
                or row["byte_end"]!=len(text[:mention.end].encode("utf-8"))
                or row["source_sha256"]!=hashlib.sha256(text.encode("utf-8")).hexdigest()):
            raise ValueError("Original Unicode/UTF-8 focus evidence drift")
        if (type(row["supported"]) is not bool
                or row["supported"]!=(case["id"] in supported)
                or row["reason"] not in allowed_reasons
                or type(row["matched_cue_families"]) is not list
                or any(type(x) is not str for x in row["matched_cue_families"])):
            raise ValueError("Original candidate support/family evidence changed")
        if not row["supported"]:
            if (row["predicted_sense"] is not None
                    or row["reason"]!="unsupported_focus"
                    or row["matched_cue_families"]):
                raise ValueError("Unsupported cases must abstain without inventing evidence")
        else:
            senses=grouped[case["focus"].casefold()]
            if row["predicted_sense"] is not None and row["predicted_sense"] not in senses:
                raise ValueError("Invented sense absent from original fixed cue inventory")
            if (row["predicted_sense"] is None)==(row["reason"]=="selected"):
                raise ValueError("Original selection/abstention reason inconsistent")
            declared={rule["family"] for rule in raw_rules
                      if rule["focus"].casefold()==case["focus"].casefold()}
            if not set(row["matched_cue_families"]).issubset(declared):
                raise ValueError("Fabricated cue family not in original reviewed source")
        preds[case["id"]]=row["predicted_sense"]
    scores={
        "abstain_all":score(cases,{c["id"]:None for c in cases},private=False),
        "unchanged_wsd010":score(cases,preds,private=False),
        "supported_only":score(tuple(c for c in cases if c["id"] in supported),
                               {k:v for k,v in preds.items() if k in supported},private=False),
        "unsupported_only":score(tuple(c for c in cases if c["id"] not in supported),
                                 {k:v for k,v in preds.items() if k not in supported},private=False),
    }
    if receipt.get("scores")!=scores:
        raise ValueError("Full-denominator benchmark score was corrupted")
    if (scores["unchanged_wsd010"]["correct"]!=19
            or scores["supported_only"]["correct"]!=12
            or scores["abstain_all"]["correct"]!=10
            or scores["unchanged_wsd010"]["unambiguous_coverage"]!=9/46
            or scores["supported_only"]["unambiguous_coverage"]!=9/11
            or scores["unchanged_wsd010"]["abstention_accuracy"]!=1):
        raise ValueError("Original previously observed negative transfer changed")
    return {
        "seed":receipt["hash_seed"],"source_commit":HEAD,
        "public_cases":56,"supported":14,"unsupported":42,
        "all_case_correct":19,"supported_correct":12,
        "abstain_controls_correct":10,
        "selected_wrong":0,"full_prediction_sha256":PREDICTION_SHA,
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    a=audit(HERE/"receipt_WSD012_seed0.json")
    b=audit(HERE/"receipt_WSD012_seed123.json")
    if {k:v for k,v in a.items() if k!="seed"}!={k:v for k,v in b.items() if k!="seed"}:
        raise ValueError("Original seeded public transfer predictions disagree")
    print(json.dumps({"original_runs":[a,b],"qualified":True},
                     indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
