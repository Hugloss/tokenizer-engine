"""EXP050: frozen, fully authored semantic cue control benchmark.

The BENCH046 challenge gold and all private sources are intentionally NOT
imported here. This experiment evaluates a fixed, independently authored
controlled capability fixture with the unmodified WSD001 conservative
selector. It is not a real-language predictor accuracy estimate.
"""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import platform
import sys

from tokenizer_engine.contextual_cues import (
    CueRule, collect_cue_evidence, compile_cue_rules, route_cue_evidence,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence,
)

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
RULES=HERE/"rules_050.json"
CASES=HERE/"cases_050.jsonl"
SOURCE_FILES=(
    "src/tokenizer_engine/contextual_cues.py",
    "src/tokenizer_engine/sense_router.py",
    "src/tokenizer_engine/sense_fusion.py",
    "experiments/anchored_cue_evidence/benchmark.py",
    "experiments/anchored_cue_evidence/rules_050.json",
    "experiments/anchored_cue_evidence/cases_050.jsonl",
)


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def read_source():
    obj=json.loads(RULES.read_text(encoding="utf-8"))
    if (type(obj) is not dict or set(obj)!={
            "schema_version","study","rights","source_scope","rules"}
            or obj["schema_version"]!=1 or obj["study"]!="EXP050"
            or obj["rights"]!="first_party_authored_synthetic_only"
            or type(obj["rules"]) is not list):
        raise ValueError("Invalid frozen first-party rule source")
    rules=compile_cue_rules(
        CueRule(**{**row,"cue":tuple(row["cue"])}) for row in obj["rules"]
    )
    cases=[]
    for line in CASES.read_text(encoding="utf-8").splitlines():
        obj=json.loads(line)
        if (type(obj) is not dict or set(obj)!={
                "id","group","language","text","focus","occurrence",
                "gold_sense","annotation"}
                or obj["language"]!="sv" or obj["annotation"]!=
                    "first-party editorial synthetic controlled cue challenge; provisional"
                or type(obj["occurrence"]) is not int
                or obj["occurrence"]<0):
            raise ValueError("Invalid fixed authored case schema")
        cases.append(obj)
    if len(cases)!=44 or len({c["id"] for c in cases})!=44:
        raise ValueError("Frozen cohort size or identity changed")
    if len([c for c in cases if c["gold_sense"] is None])!=8:
        raise ValueError("Frozen abstention controls changed")
    return rules,tuple(cases)


def global_cue_baseline(document,mention,candidates,rules):
    """Deliberately weak whole-document cue matcher for leakage control.

    Uses exactly the SAME rule declarations and original resolver, but
    ignores clause, direction and occurrence barriers. Not a public
    predictor or an alternative natural-language baseline.
    """
    raw=tuple(token.surface.casefold() for token in document.words)
    signals=[]
    for rule in rules.for_surface(mention.surface):
        wanted=tuple(token.casefold() for token in rule.cue)
        for start in range(len(raw)-len(wanted)+1):
            segment=raw[start:start+len(wanted)]
            matched=(segment==wanted if rule.match=="exact"
                     else segment[0].endswith(wanted[0]))
            if matched:
                signals.append(EvidenceSignal(
                    rule.sense_id,rule.provider,rule.family,rule.strength,
                    "global_control_not_contextual",
                ))
                break
    return route_evidence(document,mention,candidates,signals).chosen_sense


def metrics(cases,predictions,multiple):
    n=len(cases)
    clear=[c for c in cases if c["gold_sense"] is not None]
    ambiguous=[c for c in cases if c["gold_sense"] is None]
    selected=[c for c in clear if predictions[c["id"]] is not None]
    multi=[c for c in cases if c["id"] in multiple]
    return {
        "n":n,
        "exact_correct":sum(predictions[c["id"]]==c["gold_sense"] for c in cases),
        "exact_accuracy":sum(predictions[c["id"]]==c["gold_sense"]
                             for c in cases)/n,
        "answerable_n":len(clear),
        "answerable_correct":sum(predictions[c["id"]]==c["gold_sense"]
                                for c in clear),
        "answerable_coverage":len(selected)/len(clear) if clear else None,
        "selected_accuracy":sum(predictions[c["id"]]==c["gold_sense"]
                                 for c in selected)/len(selected) if selected else None,
        "abstention_n":len(ambiguous),
        "abstention_correct":sum(predictions[c["id"]] is None for c in ambiguous),
        "multioccurrence_n":len(multi),
        "multioccurrence_correct":sum(predictions[c["id"]]==c["gold_sense"]
                                   for c in multi),
        "per_group":{
            group:{
                "n":len(rows),
                "correct":sum(predictions[c["id"]]==c["gold_sense"]
                              for c in rows),
            }
            for group,rows in sorted({
                k:[c for c in cases if c["group"]==k]
                for k in {c["group"] for c in cases}
            }.items())
        }
    }


def execute():
    rules,cases=read_source()
    documents={}
    for c in cases:
        key=c["text"]
        if key not in documents:
            documents[key]=ContextDocument.from_text(key)
        doc=documents[key]
        options=rules.for_surface(c["focus"])
        if not options or c["gold_sense"] is not None and (
                c["gold_sense"] not in {r.sense_id for r in options}):
            raise ValueError("Author-frozen gold is absent from rule sense inventory")
        if len(doc.mentions(c["focus"]))<=c["occurrence"]:
            raise ValueError("Author-frozen mention was not found")
    candidates={
        focus:tuple(SenseCandidate(sense_id,"reviewed candidate "+sense_id)
                    for sense_id in sorted({r.sense_id for r in group}))
        for focus,group in rules.by_focus
    }
    if any(len(x)<2 for x in candidates.values()):
        raise ValueError("Each tested focus requires at least two competing senses")

    sources=Counter((c["text"],c["focus"]) for c in cases)
    multi={c["id"] for c in cases
           if sources[(c["text"],c["focus"])]>1}
    predictions={arm:{} for arm in ("abstain_all","global","anchored")}
    observations=[]
    for c in cases:
        doc=documents[c["text"]]
        m=doc.mentions(c["focus"])[c["occurrence"]]
        if (doc.text[m.start:m.end]!=m.surface
                or doc.byte_offsets[m.start]!=len(doc.text[:m.start].encode("utf-8"))
                or doc.byte_offsets[m.end]!=len(doc.text[:m.end].encode("utf-8"))):
            raise AssertionError("Original source/UTF-8 focus evidence drift")
        opts=candidates[c["focus"]]
        anchored=route_cue_evidence(doc,m,opts,rules)
        flat=global_cue_baseline(doc,m,opts,rules)
        predictions["abstain_all"][c["id"]]=None
        predictions["global"][c["id"]]=flat
        predictions["anchored"][c["id"]]=anchored.chosen_sense
        for match in anchored.observations:
            if (doc.text[match.cue_span.start:match.cue_span.end]
                    != match.cue_span.surface
                    or doc.byte_offsets[match.cue_span.start]!=match.byte_start
                    or doc.byte_offsets[match.cue_span.end]!=match.byte_end):
                raise AssertionError("Original cue byte offsets changed")
        observations.append({
            "id":c["id"], "group":c["group"],
            "gold":c["gold_sense"],
            "abstain_all":None,
            "global":flat,
            "anchored":anchored.chosen_sense,
            "reason":anchored.routed.decision.reason,
            "focus_start":m.start,"focus_end":m.end,
            "focus_byte_start":doc.byte_offsets[m.start],
            "focus_byte_end":doc.byte_offsets[m.end],
            "source_sha256":doc.sha256,
            "matched_cue_count":len(anchored.observations),
            "matched_cues":[
                {"sense_id":x.rule.sense_id,"family":x.rule.family,
                 "start":x.cue_span.start,"end":x.cue_span.end,
                 "byte_start":x.byte_start,"byte_end":x.byte_end,
                 "word_distance":x.word_distance}
                for x in anchored.observations
            ],
        })

    scores={name:metrics(cases,values,multi)
            for name,values in predictions.items()}
    guard=(
        scores["anchored"]["multioccurrence_correct"]>
            scores["global"]["multioccurrence_correct"]
        and scores["anchored"]["abstention_correct"]==
            scores["anchored"]["abstention_n"]
    )
    return {
        "study":"EXP050",
        "scope":"frozen_authored_controlled_capability_not_natural_language_accuracy",
        "checkout":"3d813620c10a06d92f3c8e87422bb653d5f7a949",
        "python":platform.python_version(),
        "rule_source_sha256":hashlib.sha256(RULES.read_bytes()).hexdigest(),
        "case_source_sha256":hashlib.sha256(CASES.read_bytes()).hexdigest(),
        "compiled_rule_sha256":rules.source_sha256,
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCE_FILES
        },
        "parameters":{"min_score":2.0,"min_margin":1.0,
                      "min_sources":2,"per_source_cap":3.0},
        "case_count":len(cases),
        "rule_count":len(rules.rules),
        "multioccurrence_cases":len(multi),
        "scores":scores,
        "preregistered_guard_passed":guard,
        "full_original_outcomes":observations,
        "outcomes_sha256":sha(observations),
    }


if __name__=="__main__":
    result=execute()
    print("EXP050_RECEIPT_JSON="+canonical(result).decode("utf-8"))
    for arm,entry in result["scores"].items():
        print(f'{arm}: exact {entry["exact_correct"]}/{entry["n"]}, '
              f'answerable {entry["answerable_correct"]}/{entry["answerable_n"]}, '
              f'coverage {entry["answerable_coverage"]:.3f}, '
              f'multi {entry["multioccurrence_correct"]}/'
              f'{entry["multioccurrence_n"]}, '
              f'ambiguous {entry["abstention_correct"]}/{entry["abstention_n"]}')
    print("Frozen multi-context guard:",result["preregistered_guard_passed"])
