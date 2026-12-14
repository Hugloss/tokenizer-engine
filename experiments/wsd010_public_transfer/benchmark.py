"""WSD012: source-frozen read-only transfer of WSD010 to public BENCH046.

A preexisting 56-case first-party challenge and the *already committed*
WSD010 cue rules are evaluated without any training or rule adjustment.
Gold/rationale/group/phenomenon are never passed to predict_one.
This is nonblind public stress checking, not independent heldout accuracy.
"""

import hashlib
import json
import os
from pathlib import Path
import platform

from benchmarks.context_challenges.benchmark import load_cases, score
from tokenizer_engine.contextual_cues import CueRule, compile_cue_rules, route_cue_evidence
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument


ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "benchmarks/context_challenges/cases.jsonl"
RULES = ROOT / "experiments/anchored_cue_evidence/rules_050.json"
FROZEN_CASES_GIT_BLOB = "b9c96cd03bb62bb39bfebcc0175d7f2f40ac361f"
FROZEN_RULES_GIT_BLOB = "332f1a6a5b7baab97dc0df3d71d65db1d531dc88"
EXPECTED_CASE_COUNT = 56
EXPECTED_SUPPORTED = 14
EXPECTED_UNSUPPORTED = 42
HASH_SEEDS = ("0", "123")
SOURCES = (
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


def read_original():
    with GOLD.open(encoding="utf-8") as stream:
        cases = load_cases(stream)
    original = json.loads(RULES.read_text(encoding="utf-8"))
    if (len(cases) != EXPECTED_CASE_COUNT or original.get("study") != "EXP050"
            or original.get("schema_version") != 1
            or len(original.get("rules", ())) != 29):
        raise ValueError("Frozen BENCH046/WSD010 source identity changed")
    rule_data = original["rules"]
    rules = compile_cue_rules(CueRule(**{**row, "cue": tuple(row["cue"])})
                              for row in rule_data)
    if sum(bool(rules.for_surface(case["focus"])) for case in cases) != EXPECTED_SUPPORTED:
        raise ValueError("Original supported source count changed")
    return cases, rules


def predict_one(*, identifier, text, focus, occurrence, rules):
    """Pure feature-only prediction. No gold, group, rationale or split input."""
    if type(identifier) is not str or not identifier:
        raise ValueError("expected an opaque source case ID")
    if type(text) is not str or type(focus) is not str or type(occurrence) is not int:
        raise TypeError("expected exact original source occurrence")
    doc = ContextDocument.from_text(text)
    found = doc.mentions(focus)
    if not 0 <= occurrence < len(found):
        raise ValueError("original focus occurrence is missing")
    mention = found[occurrence]
    supported = bool(rules.for_surface(focus))
    if not supported:
        return {
            "id": identifier, "focus":focus, "supported":False,
            "predicted_sense":None, "reason":"unsupported_focus",
            "source_sha256":doc.sha256,
            "start":mention.start,"end":mention.end,
            "byte_start":doc.byte_offsets[mention.start],
            "byte_end":doc.byte_offsets[mention.end],
            "matched_cue_families":(),
        }
    options=tuple(SenseCandidate(sense,"source-reviewed "+sense)
                  for sense in sorted({rule.sense_id for rule in rules.for_surface(focus)}))
    answer=route_cue_evidence(doc,mention,options,rules)
    return {
        "id":identifier,"focus":focus,"supported":True,
        "predicted_sense":answer.chosen_sense,
        "reason":answer.routed.decision.reason,
        "source_sha256":doc.sha256,
        "start":mention.start,"end":mention.end,
        "byte_start":doc.byte_offsets[mention.start],
        "byte_end":doc.byte_offsets[mention.end],
        "matched_cue_families":tuple(sorted({x.rule.family for x in answer.observations})),
    }


def run():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in HASH_SEEDS:
        raise RuntimeError("Frozen hash seed must be 0 or 123")
    cases,rules=read_original()
    original_rows=[]
    preds={}
    for c in cases:
        row=predict_one(identifier=c["id"], text=c["text"],focus=c["focus"],
                        occurrence=c["occurrence"],rules=rules)
        preds[c["id"]]=row["predicted_sense"]
        row["original_gold_sense"]=c["gold_sense"]
        row["gold_correct"]=row["predicted_sense"]==c["gold_sense"]
        original_rows.append(row)

    supported_cases=tuple(c for c in cases if rules.for_surface(c["focus"]))
    unsupported_cases=tuple(c for c in cases if not rules.for_surface(c["focus"]))
    if len(supported_cases)!=EXPECTED_SUPPORTED or len(unsupported_cases)!=EXPECTED_UNSUPPORTED:
        raise AssertionError("Original denominator changed")
    baseline={c["id"]:None for c in cases}
    candidate_score=score(cases,preds,private=False)
    baseline_score=score(cases,baseline,private=False)
    supported_score=score(supported_cases,
                          {c["id"]:preds[c["id"]] for c in supported_cases},
                          private=False)
    unsupported_score=score(unsupported_cases,
                            {c["id"]:preds[c["id"]] for c in unsupported_cases},
                            private=False)

    return {
        "study":"WSD012",
        "scope":"nonblind_preexisting_public_stress_no_retraining",
        "source_main_before_experiment":"0d3d5d1ca82889bdb7565187cb80e87f3dd347c0",
        "original_bench046_git_blob":FROZEN_CASES_GIT_BLOB,
        "original_wsd010_rules_git_blob":FROZEN_RULES_GIT_BLOB,
        "python":platform.python_version(),"hash_seed":seed,
        "case_source_sha256":hashlib.sha256(GOLD.read_bytes()).hexdigest(),
        "rule_source_sha256":hashlib.sha256(RULES.read_bytes()).hexdigest(),
        "rule_compiler_sha256":rules.source_sha256,
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "all_cases":len(cases),
        "supported_cases":len(supported_cases),
        "unsupported_cases":len(unsupported_cases),
        "scores":{
            "abstain_all":baseline_score,
            "unchanged_wsd010":candidate_score,
            "supported_only":supported_score,
            "unsupported_only":unsupported_score,
        },
        "all_original_predictions":original_rows,
        "full_prediction_sha256":sha(original_rows),
    }


if __name__=="__main__":
    data=run()
    print("WSD012_RECEIPT_JSON="+canonical(data).decode("utf-8"),flush=True)
    for name,row in data["scores"].items():
        print(f'{name}: n={row["n"]}, exact {row["correct"]}, '
              f'coverage={row["unambiguous_coverage"]}, '
              f'contrast={row.get("contrast_groups_exact",0)}/'
              f'{row.get("contrast_groups",0)}')
