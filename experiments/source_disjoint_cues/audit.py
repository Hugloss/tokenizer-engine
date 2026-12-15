"""WSD013 independent original-Git-source, full-outcome and span-provenance audit.

Never calls candidate cue selection or imports WSD013 benchmark scoring
functions. All 38 original predictions, accepted, suppressed and conflicting
source spans are retained and audited without using private/third-party data.
"""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PARENT_SHA="6de23b8fabd26e67fe492b4a4475929cbdd4b61c"
LEGACY_COMMIT="1eb807d438cda9063fecdd5b3f00cbed828f630c"
CANDIDATE_COMMIT="b257103884d10f77b697d5ed8942016238b1cf5c"
OLD_WSD010_CODE_SHA="c62f37c312661d49a845729ccfa2947604d2482f7b183f31b34c21985a483fb6"
OLD_OUTCOME_SHA="5a4044e89c5236ae8224890d3a4daa7405e74c20fea3b8407ad11e5ed8d3a04a"
NEW_OUTCOME_SHA="18733f277204a8b48376effdf44d8360b0af115e4b9f57ef549de688d2397442"
RULES_SHA="0c94e0e4c071c778dcba3ab0b9f841dd04a1496571adaf474af7fb75190ecaf4"
CASES_SHA="36ffb7f0943d4ef6f91fdb8f634e23f32a6a95223e8ee71df9b44e8d56ce9f58"
GROUP_SIZES={"alias":3,"conflict":3,"nested":2,
             "positive":12,"punctuation":8,"vertical":10}
GROUPS=tuple(sorted(GROUP_SIZES))


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def git_source(commit,path):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def original_data():
    cases_bytes=(HERE/"cases_013.jsonl").read_bytes()
    rules_bytes=(HERE/"rules_013.json").read_bytes()
    if (hashlib.sha256(cases_bytes).hexdigest()!=CASES_SHA
            or hashlib.sha256(rules_bytes).hexdigest()!=RULES_SHA
            or git_source(LEGACY_COMMIT,"experiments/source_disjoint_cues/cases_013.jsonl")!=cases_bytes
            or git_source(LEGACY_COMMIT,"experiments/source_disjoint_cues/rules_013.json")!=rules_bytes):
        raise ValueError("Frozen original authored cases or review rules were modified")
    # JSONL physical delimiter is U+000A only: str.splitlines would
    # incorrectly split on NEL/U+2028/U+2029 embedded in JSON strings.
    cases=tuple(json.loads(x) for x in cases_bytes.decode("utf-8").split("\n") if x)
    rule_map=json.loads(rules_bytes)["rule_sets"]
    if (len(cases)!=38 or len({c["id"] for c in cases})!=38
            or Counter(c["group"] for c in cases)!=GROUP_SIZES
            or set(rule_map)!={"base","alias","nested","conflict"}):
        raise ValueError("Frozen source case or rule-group count was changed")
    return cases,rule_map


def _check_original_headers(legacy,candidate):
    if (legacy.get("study")!="WSD013"
            or legacy.get("role")!="preimplementation_original_WSD010_source_baseline"
            or legacy.get("original_parent_main_sha")!=PARENT_SHA
            or legacy.get("tested_commit")!=LEGACY_COMMIT
            or legacy.get("original_outcome_sha256")!=OLD_OUTCOME_SHA
            or legacy.get("n")!=38
            or legacy.get("case_source_sha256")!=CASES_SHA
            or legacy.get("rule_source_sha256")!=RULES_SHA
            or candidate.get("study")!="WSD013"
            or candidate.get("scope")!=
              "first_party_authored_source_evidence_safety_not_semantic_accuracy"
            or candidate.get("parent_main_sha")!=PARENT_SHA
            or candidate.get("original_preimplementation_head")!=LEGACY_COMMIT
            or candidate.get("original_preimplementation_outcome_sha256")!=OLD_OUTCOME_SHA
            or candidate.get("original_rules_sha256")!=RULES_SHA
            or candidate.get("original_cases_sha256")!=CASES_SHA
            or candidate.get("measured_candidate_head")!=CANDIDATE_COMMIT
            or candidate.get("n")!=38):
        raise ValueError("Original preimplementation or measured candidate identity changed")
    if (legacy.get("hash_seed") not in ("0","123")
            or legacy.get("hash_seed")!=candidate.get("hash_seed")
            or type(legacy.get("python")) is not str
            or not legacy["python"].startswith("3.11.")
            or type(candidate.get("python")) is not str
            or not candidate["python"].startswith("3.11.")):
        raise ValueError("Original Python hash seed/run identity changed")
    if (legacy.get("source_sha256",{}).get(
            "src/tokenizer_engine/contextual_cues.py")!=OLD_WSD010_CODE_SHA):
        raise ValueError("Original WSD010 source SHA was not preserved")


def _check_source_files(payload,commit):
    files=payload.get("source_sha256")
    if type(files) is not dict or not files:
        raise ValueError("Source Git byte-fingerprint inventory missing")
    for path,fp in files.items():
        if (type(path) is not str or path.startswith("/")
                or ".." in Path(path).parts or not path.startswith(
                    ("src/tokenizer_engine/","experiments/source_disjoint_cues/"))):
            raise ValueError("Unsafe or unrelated source fingerprint")
        if fp!=hashlib.sha256(git_source(commit,path)).hexdigest():
            raise ValueError(f"{path}: original exact Git source fingerprint changed")


def _source_lineage(cases,legacy,candidate):
    old_rows=legacy.get("all_original_predictions")
    new_rows=candidate.get("all_original_comparisons")
    if (type(old_rows) is not list or type(new_rows) is not list
            or len(old_rows)!=38 or len(new_rows)!=38
            or legacy.get("original_outcome_sha256")!=sha(old_rows)
            or sha(old_rows)!=OLD_OUTCOME_SHA
            or candidate.get("all_comparisons_sha256")!=sha(new_rows)
            or sha(new_rows)!=NEW_OUTCOME_SHA):
        raise ValueError("Full original unfiltered case outcome SHA pin changed")
    return tuple(zip(cases,old_rows,new_rows))


def _check_trace(trace,text,mention,rule_group):
    if (type(trace) is not dict or set(trace)!={
            "sense_id","family","cue","start","end","byte_start",
            "byte_end","word_distance"}):
        raise ValueError("Original cue trace shape changed")
    start,end=trace["start"],trace["end"]
    if (type(start) is not int or type(end) is not int
            or not 0<=start<end<=len(text)
            or trace["byte_start"]!=len(text[:start].encode("utf-8"))
            or trace["byte_end"]!=len(text[:end].encode("utf-8"))
            or type(trace["word_distance"]) is not int
            or not 1<=trace["word_distance"]<=6):
        raise ValueError("Original Unicode/UTF-8 cue location changed")
    if start<mention.end() and end>mention.start():
        raise ValueError("Cue illegally overlaps annotated focus source")
    if not any(
        rule["sense_id"]==trace["sense_id"]
        and rule["family"]==trace["family"]
        and rule["cue"]==trace["cue"]
        for rule in rule_group
    ):
        raise ValueError("Original cue source was not reviewed for this rule set")


def inspect(legacy,candidate):
    _check_original_headers(legacy,candidate)
    _check_source_files(legacy,LEGACY_COMMIT)
    _check_source_files(candidate,CANDIDATE_COMMIT)
    if git_source(LEGACY_COMMIT,"src/tokenizer_engine/contextual_cues.py")==git_source(
           CANDIDATE_COMMIT,"src/tokenizer_engine/contextual_cues.py"):
        raise ValueError("Baseline and safety candidate implementations are identical")
    cases,sets=original_data()
    triples=_source_lineage(cases,legacy,candidate)
    per_group={}
    all_rows=[]
    for case,old,new in triples:
        if (old.get("id")!=case["id"] or new.get("id")!=case["id"]
                or old.get("group")!=case["group"]
                or new.get("group")!=case["group"]
                or old.get("rule_set")!=case["rule_set"]
                or new.get("rule_set")!=case["rule_set"]
                or old.get("boundary_expected")!=case["boundary_expected"]
                or new.get("boundary_expected")!=case["boundary_expected"]
                or old.get("disjoint_expected")!=case["disjoint_expected"]
                or new.get("disjoint_expected")!=case["disjoint_expected"]
                or new.get("legacy_predicted")!=old.get("predicted")
                or new.get("legacy_reason")!=old.get("reason")
                or new.get("legacy_matched")!=old.get("matched")):
            raise ValueError("Original case/label/baseline observation identity changed")
        text=case["text"]
        matches=tuple(re.finditer(
            r"(?<!\w)"+re.escape(case["focus"])+r"(?!\w)",
            text,flags=re.IGNORECASE | re.UNICODE,
        ))
        occurrence=case["occurrence"]
        if type(occurrence) is not int or not 0<=occurrence<len(matches):
            raise ValueError("Original focus occurrence missing from exact source")
        m=matches[occurrence]
        for record in (old,new):
            if (record.get("document_sha256")!=hashlib.sha256(
                    text.encode("utf-8")).hexdigest()
                    or record.get("start")!=m.start()
                    or record.get("end")!=m.end()
                    or record.get("byte_start")!=len(text[:m.start()].encode("utf-8"))
                    or record.get("byte_end")!=len(text[:m.end()].encode("utf-8"))):
                raise ValueError("Original source/Unicode/UTF-8 focus identity changed")
        rule_group=sets[case["rule_set"]]
        for trace in old["matched"]:
            _check_trace(trace,text,m,rule_group)
        observations=new.get("observations")
        accepted=new.get("accepted")
        suppressed=new.get("suppressed")
        conflicting=new.get("conflicting")
        if not all(type(v) is list for v in (observations,accepted,suppressed,conflicting)):
            raise ValueError("Original accepted/suppressed cue trace missing")
        for trace in observations:
            _check_trace(trace,text,m,rule_group)
        # Sorted fingerprints avoid assuming a specific cosmetic output
        # order, while preserving the original full-array source hash pin.
        all_evidence=Counter(canonical(x) for x in observations)
        split_evidence=Counter(canonical(x) for x in accepted+suppressed)
        if all_evidence!=split_evidence:
            raise ValueError("Unaccounted source-cue acceptance or suppression")
        for trace in conflicting:
            if trace not in suppressed:
                raise ValueError("Conflicting cue was not suppressed")
        for a in range(len(accepted)):
            for b in range(a+1,len(accepted)):
                p,q=accepted[a],accepted[b]
                if not (p["end"]<=q["start"] or q["end"]<=p["start"]):
                    raise ValueError("Accepted cues still share exact original source spans")
        allowed={r["sense_id"] for r in rule_group}
        for field in ("legacy_predicted","boundary_predicted","disjoint_predicted"):
            answer=new[field]
            if answer is not None and answer not in allowed:
                raise ValueError("Invented sense not declared in original reviewed rules")
        if (new.get("boundary_predicted")!=case["boundary_expected"]
                or new.get("disjoint_predicted")!=case["disjoint_expected"]):
            raise ValueError("Original safety gate expected outcome was violated")
        if case["group"]=="positive":
            if (old["predicted"]!=case["boundary_expected"]
                    or new["boundary_predicted"]!=old["predicted"]
                    or new["disjoint_predicted"]!=old["predicted"]
                    or suppressed or conflicting):
                raise ValueError("Original positive same-line source evidence regressed")
        if (new["disjoint_predicted"] is not None
                and new["disjoint_reason"]!="selected"):
            raise ValueError("Selected sense was not supported by original WSD001")
        if case["disjoint_expected"] is None and new["disjoint_predicted"] is not None:
            raise ValueError("Unsafe source-disjoint meaning selection")
        all_rows.append(new)

    counts=Counter(c["group"] for c in cases)
    if (dict(sorted(counts.items()))!=GROUP_SIZES
            or candidate.get("group_sizes")!=GROUP_SIZES
            or candidate.get("legacy_correct_strict")!=legacy.get("disjoint_correct")
            or candidate.get("legacy_correct_boundary")!=legacy.get("boundary_correct")
            or legacy.get("disjoint_correct")!=17
            or legacy.get("boundary_correct")!=21
            or candidate.get("strict_correct")!=38
            or candidate.get("corrected_boundary_correct")!=38
            or candidate.get("positive_count")!=12
            or candidate.get("original_positive_preserved")!=12
            or candidate.get("boundary_errors")!=[]
            or candidate.get("strict_errors")!=[]
            or candidate.get("preregistered_safety_gate_passed") is not True):
        raise ValueError("Original complete safety denominator or frozen gate changed")
    expected_groups={
        name:{
            "n":count,
            "legacy_unsafe":sum(x["legacy_predicted"] is not None
                                and x["disjoint_expected"] is None
                                for x in all_rows if x["group"]==name),
            "corrected_boundary_correct":sum(
                x["boundary_predicted"]==x["boundary_expected"]
                for x in all_rows if x["group"]==name),
            "strict_correct":sum(
                x["disjoint_predicted"]==x["disjoint_expected"]
                for x in all_rows if x["group"]==name),
            "suppressed_original_cue_claims":sum(
                len(x["suppressed"]) for x in all_rows if x["group"]==name),
            "conflicting_claims":sum(
                len(x["conflicting"]) for x in all_rows if x["group"]==name),
        }
        for name,count in sorted(counts.items())
    }
    if candidate.get("per_group")!=expected_groups:
        raise ValueError("Original per-group source safety metrics were corrupted")
    return {
        "seed":candidate["hash_seed"],"baseline_commit":LEGACY_COMMIT,
        "candidate_commit":CANDIDATE_COMMIT,
        "source_counterfactual_cases":38,"positive_preserved":12,
        "original_boundary_correct":21,"revised_boundary_correct":38,
        "original_disjoint_correct":17,"revised_disjoint_correct":38,
        "total_prevented_false_selections":21,
        "legacy_full_sha":OLD_OUTCOME_SHA,
        "candidate_full_sha":NEW_OUTCOME_SHA,
    }


def audit(seed):
    if seed not in ("0","123"):
        raise ValueError("Original seeded receipt must be 0 or 123")
    legacy=json.loads((HERE/f"legacy_013_seed{seed}.json").read_text(encoding="utf-8"))
    candidate=json.loads((HERE/f"receipt_WSD013_seed{seed}.json").read_text(encoding="utf-8"))
    return inspect(legacy,candidate)


if __name__=="__main__":
    a=audit("0")
    b=audit("123")
    if {k:v for k,v in a.items() if k!="seed"}!={k:v for k,v in b.items() if k!="seed"}:
        raise ValueError("Original two seeded source-safety outcomes disagree")
    print(json.dumps({"original_seeded_runs":[a,b],"qualified":True},
                     indent=2,sort_keys=True))
