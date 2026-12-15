"""WSD013 source-frozen legacy WSD010 baseline, before any candidate change.

Run only on the committed WSD010 parent source. Reads first-party controlled
safety expectations for *scoring after inference*, never prediction. No
trained model, private text, BENCH046 labels, or modified lexical rules.
"""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform

from tokenizer_engine.contextual_cues import CueRule, compile_cue_rules, route_cue_evidence
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PARENT_SHA="6de23b8fabd26e67fe492b4a4475929cbdd4b61c"
SOURCES=(
    "src/tokenizer_engine/contextual_cues.py",
    "src/tokenizer_engine/sense_router.py",
    "src/tokenizer_engine/sense_fusion.py",
    "experiments/source_disjoint_cues/PROTOCOL_WSD013.md",
    "experiments/source_disjoint_cues/rules_013.json",
    "experiments/source_disjoint_cues/cases_013.jsonl",
    "experiments/source_disjoint_cues/baseline_013.py",
)


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def read_source():
    rules_json=json.loads((HERE/"rules_013.json").read_text(encoding="utf-8"))
    if (type(rules_json) is not dict or rules_json.get("study")!="WSD013"
            or rules_json.get("schema_version")!=1
            or rules_json.get("rights")!="first_party_authored_synthetic_only"
            or set(rules_json.get("rule_sets",{}))!={
                "base","alias","nested","conflict"
            }):
        raise ValueError("Frozen WSD013 source rule groups changed")
    by_group={}
    for name,rows in rules_json["rule_sets"].items():
        by_group[name]=compile_cue_rules(
            CueRule(**{**row,"cue":tuple(row["cue"])}) for row in rows
        )
    cases=tuple(json.loads(line) for line in
                (HERE/"cases_013.jsonl").read_text(encoding="utf-8").split("\n") if line)
    if (len(cases)!=38 or len({c["id"] for c in cases})!=38
            or not all(c["rule_set"] in by_group for c in cases)):
        raise ValueError("Frozen original 38-case source cohort changed")
    return cases,by_group


def route_one(*,source,focus,occurrence,rules):
    """Pure original route: no case ID or expected decision is passed."""
    doc=ContextDocument.from_text(source)
    chosen=doc.mentions(focus)
    if type(occurrence) is not int or not 0<=occurrence<len(chosen):
        raise ValueError("invalid original focus occurrence")
    mention=chosen[occurrence]
    candidates=tuple(
        SenseCandidate(s,"reviewed "+s)
        for s in sorted({rule.sense_id for rule in rules.rules})
    )
    decision=route_cue_evidence(doc,mention,candidates,rules)
    if decision.document_sha256!=doc.sha256:
        raise AssertionError("Original source hash changed")
    traces=[]
    for entry in decision.observations:
        s=entry.cue_span
        if doc.byte_offsets[s.start]!=entry.byte_start or doc.byte_offsets[s.end]!=entry.byte_end:
            raise AssertionError("Original UTF-8 cue coordinate was lost")
        traces.append({
            "sense_id":entry.rule.sense_id,
            "family":entry.rule.family,
            "cue":list(entry.rule.cue),
            "start":s.start,"end":s.end,
            "byte_start":entry.byte_start,"byte_end":entry.byte_end,
            "word_distance":entry.word_distance,
        })
    return {
        "predicted":decision.chosen_sense,
        "reason":decision.routed.decision.reason,
        "document_sha256":doc.sha256,
        "start":mention.start,"end":mention.end,
        "byte_start":doc.byte_offsets[mention.start],
        "byte_end":doc.byte_offsets[mention.end],
        "matched":traces,
    }


def run():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in ("0","123"):
        raise RuntimeError("Frozen baseline requires Python hash seed 0 or 123")
    cases,groups=read_source()
    outcomes=[]
    for case in cases:
        got=route_one(source=case["text"],focus=case["focus"],
                      occurrence=case["occurrence"],rules=groups[case["rule_set"]])
        outcomes.append({
            "id":case["id"],"rule_set":case["rule_set"],
            "group":case["group"],
            "boundary_expected":case["boundary_expected"],
            "disjoint_expected":case["disjoint_expected"],
            **got,
        })
    counts=Counter(c["group"] for c in cases)
    return {
        "study":"WSD013",
        "role":"preimplementation_original_WSD010_source_baseline",
        "original_parent_main_sha":PARENT_SHA,
        "tested_commit":os.environ.get("GITHUB_SHA","unverified_local"),
        "python":platform.python_version(),"hash_seed":seed,
        "rule_source_sha256":hashlib.sha256((HERE/"rules_013.json").read_bytes()).hexdigest(),
        "case_source_sha256":hashlib.sha256((HERE/"cases_013.jsonl").read_bytes()).hexdigest(),
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "n":len(cases),
        "group_sizes":dict(sorted(counts.items())),
        "boundary_correct":sum(row["predicted"]==row["boundary_expected"]
                               for row in outcomes),
        "disjoint_correct":sum(row["predicted"]==row["disjoint_expected"]
                               for row in outcomes),
        "all_original_predictions":outcomes,
        "original_outcome_sha256":sha(outcomes),
    }


if __name__=="__main__":
    report=run()
    print("WSD013_LEGACY_JSON="+canonical(report).decode("utf-8"),flush=True)
    for name,count in report["group_sizes"].items():
        group=[x for x in report["all_original_predictions"] if x["group"]==name]
        print(f'{name}: n={count}, old-vs-boundary={sum(x["predicted"]==x["boundary_expected"] for x in group)} '
              f'old-vs-strict={sum(x["predicted"]==x["disjoint_expected"] for x in group)}')
