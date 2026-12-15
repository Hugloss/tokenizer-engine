"""WSD021 original WSD008 exact-source prepatch frame matcher baseline.

This file is committed and run with WSD008 byte-identical to base main
BEFORE source change. All authored 36 expectations enter ONLY the scorer;
frame inference receives exact text, explicit focus occurrence and
original reviewed rules without labels, groups or expected senses.
"""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform

from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
from tokenizer_engine.sense_router import ContextDocument


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PARENT_SHA="3e153f18dc7193bc49eeedbe27b9e1766e478842"
SOURCES=(
    "src/tokenizer_engine/contextual_frames.py",
    "src/tokenizer_engine/source_gaps.py",
    "experiments/mention_local_frames/PROTOCOL_WSD021.md",
    "experiments/mention_local_frames/frame_rules.json",
    "experiments/mention_local_frames/cases.jsonl",
    "experiments/mention_local_frames/baseline.py",
)
FRAME_FIELDS=(
    "before","after","cue_before_any","cue_after_any",
    "block_before_any","block_after_any","compound_lexemes",
)


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def read_source():
    rules=json.loads((HERE/"frame_rules.json").read_text(encoding="utf-8"))
    if (type(rules) is not dict or rules.get("schema_version")!=1
            or rules.get("study")!="WSD021"
            or rules.get("source_main")!=PARENT_SHA
            or rules.get("rights")!="first_party_authored_synthetic_only"
            or set(rules.get("rule_groups",{}))!={
                "movement_window","key_before_window","ordered_direction",
                "ordered_towel","towel_blocker",
            }):
        raise ValueError("Frozen WSD021 reviewed rules changed")
    groups={}
    for name, items in rules["rule_groups"].items():
        frames=[]
        for item in items:
            row=dict(item)
            for field in FRAME_FIELDS:
                row[field]=tuple(row[field])
            frames.append(ContextFrame(**row))
        groups[name]=ContextFrameIndex(frames)
    # Exact JSONL record delimiter U+000A. splitlines() would interpret
    # actual Unicode NEL and paragraph separators *inside* JSON strings.
    cases=tuple(json.loads(x) for x in
                (HERE/"cases.jsonl").read_text(encoding="utf-8").split("\n") if x)
    if len(cases)!=36 or len({c["id"] for c in cases})!=36:
        raise ValueError("Frozen WSD021 36 reviewed case count/IDs changed")
    for case in cases:
        if case["rule_group"] not in groups or not case["expected_senses"]==sorted(
                case["expected_senses"]):
            raise ValueError("Unknown group or unsorted source-reviewed expected senses")
    return cases,groups


def predict(source,focus,occurrence,frames):
    """Pure original model-facing WSD008 source input; no gold/labels."""
    doc=ContextDocument.from_text(source)
    mentions=doc.mentions(focus)
    if type(occurrence) is not int or not 0<=occurrence<len(mentions):
        raise ValueError("Source occurrence missing or malformed")
    mention=mentions[occurrence]
    evidence=frames.match(doc,mention)
    if (evidence.document_sha256!=doc.sha256
            or evidence.frames_sha256!=frames.source_sha256
            or evidence.mention!=mention):
        raise AssertionError("Original WSD008 evidence fingerprint mismatch")
    return {
        "document_sha256":doc.sha256,
        "frame_source_sha256":frames.source_sha256,
        "start":mention.start,"end":mention.end,
        "byte_start":doc.byte_offsets[mention.start],
        "byte_end":doc.byte_offsets[mention.end],
        "matched_frames":list(evidence.matched_frames),
        "matched_senses":list(evidence.matched_senses),
        "reason":evidence.reason,
        "signals":[
            {"sense_id":x.sense_id,"provider":x.provider,
             "family":x.family,"strength":x.strength}
            for x in evidence.signals
        ],
    }


def run():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in ("0","123"):
        raise RuntimeError("Frozen WSD021 original source requires seed 0 or 123")
    cases,groups=read_source()
    outcomes=[]
    for case in cases:
        result=predict(
            case["source"],case["focus"],case["occurrence"],
            groups[case["rule_group"]],
        )
        outcomes.append({
            "id":case["id"],"rule_group":case["rule_group"],
            "group":case["group"],"expected_senses":case["expected_senses"],
            **result,
        })
    sizes=Counter(c["group"] for c in cases)
    per_group={
        name:{
            "n":count,
            "correct":sum(x["matched_senses"]==x["expected_senses"]
                          for x in outcomes if x["group"]==name),
            "false_matches":sum(
                bool(x["matched_senses"]) and not x["expected_senses"]
                for x in outcomes if x["group"]==name),
            "false_conflicts":sum(
                x["reason"]=="conflicting_senses"
                for x in outcomes if x["group"]==name),
        }
        for name,count in sorted(sizes.items())
    }
    return {
        "study":"WSD021",
        "role":"original_byte_identical_WSD008_source_baseline",
        "parent_sha":PARENT_SHA,
        "tested_commit":os.environ.get("GITHUB_SHA","unverified_local"),
        "python":platform.python_version(),"hash_seed":seed,
        "n":len(outcomes),
        "case_source_sha256":hashlib.sha256((HERE/"cases.jsonl").read_bytes()).hexdigest(),
        "frame_rules_sha256":hashlib.sha256((HERE/"frame_rules.json").read_bytes()).hexdigest(),
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "correct":sum(x["matched_senses"]==x["expected_senses"]
                      for x in outcomes),
        "unsafe_nonempty_on_required_empty":sum(
            bool(x["matched_senses"]) and not x["expected_senses"]
            for x in outcomes),
        "false_conflicts":sum(x["reason"]=="conflicting_senses"
                              for x in outcomes),
        "per_group":per_group,
        "outcomes":outcomes,
        "outcomes_sha256":sha(outcomes),
    }


if __name__=="__main__":
    result=run()
    print("WSD021_LEGACY_JSON="+canonical(result).decode("utf-8"),flush=True)
    for name,metric in result["per_group"].items():
        print(f'{name}: n={metric["n"]}, correct={metric["correct"]}, '
              f'false_matches={metric["false_matches"]}, '
              f'conflicts={metric["false_conflicts"]}')
