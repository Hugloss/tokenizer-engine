"""WSD013: source-frozen safety-only postchange evaluation.

Compare the *archived* preimplementation WSD010 original observations
against two current source-identical arms:
  1. same public route_cue_evidence with stricter same-line boundaries;
  2. new opt-in route_nonoverlapping_cue_evidence with explicit suppression.

No training, lexical source changes or use of public BENCH046 gold.
"""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform

from experiments.source_disjoint_cues.baseline_013 import canonical, read_source, sha
from tokenizer_engine.contextual_cues import (
    route_cue_evidence, route_nonoverlapping_cue_evidence,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FROZEN_PARENT="6de23b8fabd26e67fe492b4a4475929cbdd4b61c"
FROZEN_ORIGINAL_PRED_SHA="5a4044e89c5236ae8224890d3a4daa7405e74c20fea3b8407ad11e5ed8d3a04a"
FROZEN_RULE_SHA="0c94e0e4c071c778dcba3ab0b9f841dd04a1496571adaf474af7fb75190ecaf4"
FROZEN_CASE_SHA="36ffb7f0943d4ef6f91fdb8f634e23f32a6a95223e8ee71df9b44e8d56ce9f58"
SOURCE_FILES=(
    "src/tokenizer_engine/contextual_cues.py",
    "src/tokenizer_engine/sense_router.py",
    "src/tokenizer_engine/sense_fusion.py",
    "experiments/source_disjoint_cues/PROTOCOL_WSD013.md",
    "experiments/source_disjoint_cues/cases_013.jsonl",
    "experiments/source_disjoint_cues/rules_013.json",
    "experiments/source_disjoint_cues/benchmark_013.py",
)


def _trace(item):
    s=item.cue_span
    return {
        "sense_id":item.rule.sense_id,"family":item.rule.family,
        "cue":list(item.rule.cue),"start":s.start,"end":s.end,
        "byte_start":item.byte_start,"byte_end":item.byte_end,
        "word_distance":item.word_distance,
    }


def _outcome(*,source,focus,occurrence,rules):
    doc=ContextDocument.from_text(source)
    mentions=doc.mentions(focus)
    if type(occurrence) is not int or not 0<=occurrence<len(mentions):
        raise ValueError("Invalid original focus occurrence")
    m=mentions[occurrence]
    candidates=tuple(
        SenseCandidate(sense_id,"source-reviewed "+sense_id)
        for sense_id in sorted({rule.sense_id for rule in rules.rules})
    )
    corrected=route_cue_evidence(doc,m,candidates,rules)
    strict=route_nonoverlapping_cue_evidence(doc,m,candidates,rules)
    audit=strict.audit
    if (corrected.observations!=audit.observations
            or corrected.document_sha256!=audit.document_sha256
            or corrected.rules_sha256!=audit.rules_sha256):
        raise AssertionError("Original source evidence diverges in explicit audited mode")
    raw=[_trace(x) for x in audit.observations]
    for x in audit.observations:
        s=x.cue_span
        if doc.text[s.start:s.end]!=s.surface or (
                doc.byte_offsets[s.start],doc.byte_offsets[s.end])!=(
                x.byte_start,x.byte_end):
            raise AssertionError("Original cue source byte offsets changed")
    return {
        "document_sha256":doc.sha256,
        "start":m.start,"end":m.end,
        "byte_start":doc.byte_offsets[m.start],
        "byte_end":doc.byte_offsets[m.end],
        "boundary_predicted":corrected.chosen_sense,
        "boundary_reason":corrected.routed.decision.reason,
        "disjoint_predicted":strict.chosen_sense,
        "disjoint_reason":strict.routed.decision.reason,
        "observations":raw,
        "accepted":[_trace(x) for x in audit.accepted],
        "suppressed":[_trace(x) for x in audit.suppressed],
        "conflicting":[_trace(x) for x in audit.conflicting],
    }


def run():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in ("0","123"):
        raise RuntimeError("WSD013 safety study requires hash seed 0 or 123")
    cases,groups=read_source()
    legacy=json.loads((HERE/f"legacy_013_seed{seed}.json").read_text(encoding="utf-8"))
    if (legacy["original_outcome_sha256"]!=FROZEN_ORIGINAL_PRED_SHA
            or legacy["original_parent_main_sha"]!=FROZEN_PARENT
            or legacy["rule_source_sha256"]!=FROZEN_RULE_SHA
            or legacy["case_source_sha256"]!=FROZEN_CASE_SHA
            or legacy["hash_seed"]!=seed
            or legacy["n"]!=38):
        raise ValueError("Original untouched baseline source receipt mismatch")
    if (hashlib.sha256((HERE/"rules_013.json").read_bytes()).hexdigest()
            !=FROZEN_RULE_SHA
            or hashlib.sha256((HERE/"cases_013.jsonl").read_bytes()).hexdigest()
            !=FROZEN_CASE_SHA):
        raise ValueError("Frozen unchanged first-party cue/case inputs were modified")
    old={x["id"]:x for x in legacy["all_original_predictions"]}
    if len(old)!=38:
        raise ValueError("Original archived baseline lost a case")
    outputs=[]
    for c in cases:
        got=_outcome(source=c["text"],focus=c["focus"],
                     occurrence=c["occurrence"],rules=groups[c["rule_set"]])
        original=old[c["id"]]
        for field in ("document_sha256","start","end","byte_start","byte_end"):
            if got[field]!=original[field]:
                raise AssertionError("Original source coordinate changed: "+c["id"])
        outputs.append({
            "id":c["id"],"rule_set":c["rule_set"],"group":c["group"],
            "boundary_expected":c["boundary_expected"],
            "disjoint_expected":c["disjoint_expected"],
            "legacy_predicted":original["predicted"],
            "legacy_reason":original["reason"],
            "legacy_matched":original["matched"],
            **got,
        })
    groups_count=Counter(x["group"] for x in outputs)
    per_group={
        name:{
            "n":count,
            "legacy_unsafe":sum(x["legacy_predicted"] is not None
                                and x["disjoint_expected"] is None
                                for x in outputs if x["group"]==name),
            "corrected_boundary_correct":sum(
                x["boundary_predicted"]==x["boundary_expected"]
                for x in outputs if x["group"]==name),
            "strict_correct":sum(
                x["disjoint_predicted"]==x["disjoint_expected"]
                for x in outputs if x["group"]==name),
            "suppressed_original_cue_claims":sum(
                len(x["suppressed"]) for x in outputs if x["group"]==name),
            "conflicting_claims":sum(
                len(x["conflicting"]) for x in outputs if x["group"]==name),
        }
        for name,count in sorted(groups_count.items())
    }
    bad_boundary=tuple(x["id"] for x in outputs
                       if x["boundary_predicted"]!=x["boundary_expected"])
    bad_strict=tuple(x["id"] for x in outputs
                     if x["disjoint_predicted"]!=x["disjoint_expected"])
    positive=tuple(x for x in outputs if x["group"]=="positive")
    safe=(not bad_boundary and not bad_strict
          and all(x["boundary_predicted"]==x["legacy_predicted"]==
                  x["disjoint_predicted"]==x["disjoint_expected"]
                  for x in positive)
          and all(x["disjoint_predicted"] is None
                  for x in outputs if x["group"]!="positive"))
    return {
        "study":"WSD013",
        "scope":"first_party_authored_source_evidence_safety_not_semantic_accuracy",
        "parent_main_sha":FROZEN_PARENT,
        "original_preimplementation_head":legacy["tested_commit"],
        "original_preimplementation_outcome_sha256":FROZEN_ORIGINAL_PRED_SHA,
        "original_rules_sha256":FROZEN_RULE_SHA,
        "original_cases_sha256":FROZEN_CASE_SHA,
        "measured_candidate_head":os.environ.get("GITHUB_SHA","unverified_local"),
        "python":platform.python_version(),"hash_seed":seed,
        "n":len(outputs),
        "group_sizes":dict(sorted(groups_count.items())),
        "legacy_correct_strict":legacy["disjoint_correct"],
        "legacy_correct_boundary":legacy["boundary_correct"],
        "corrected_boundary_correct":38-len(bad_boundary),
        "strict_correct":38-len(bad_strict),
        "boundary_errors":bad_boundary,
        "strict_errors":bad_strict,
        "original_positive_preserved":sum(
            x["boundary_predicted"]==x["legacy_predicted"]==
            x["disjoint_predicted"]==x["disjoint_expected"] for x in positive),
        "positive_count":len(positive),
        "preregistered_safety_gate_passed":safe,
        "per_group":per_group,
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCE_FILES
        },
        "all_original_comparisons":outputs,
        "all_comparisons_sha256":sha(outputs),
    }


if __name__=="__main__":
    result=run()
    print("WSD013_CANDIDATE_JSON="+canonical(result).decode("utf-8"),flush=True)
    for name,row in result["per_group"].items():
        print(f'{name}: n={row["n"]} legacy-unsafe={row["legacy_unsafe"]} '
              f'boundary={row["corrected_boundary_correct"]}/{row["n"]} '
              f'strict={row["strict_correct"]}/{row["n"]} '
              f'suppressed={row["suppressed_original_cue_claims"]}')
    print("Original safety gate:",result["preregistered_safety_gate_passed"])
