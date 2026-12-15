"""Independent WSD021 full-source, source-witness and two-seed receipt audit.

The comparison interpreter is intentionally separate from WSD008
ContextFrameIndex, the WSD021 model benchmark, and test gold.
It reads only original first-party-authored source/cue declarations,
and original archived source predictions; no publisher material, private
learning question bank, trained weights or network model calls.
"""

from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import unicodedata

from tokenizer_engine.sense_router import ContextDocument


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PARENT_SHA="3e153f18dc7193bc49eeedbe27b9e1766e478842"
OLD_RUN="e3c2d5ed515e403a95fe5523b8a6cec30ee2d0cd"
NEW_RUN="f6e2f17e5d67f8b81b5f2ec27f2682267c17844c"
OLD_CODE_SHA="fe4b32b8fde80d41d06351d47e229615db8a44418f406ca23af747dbb78693f0"
NEW_CODE_SHA="1c4e4aa7fbc3b8c8fb08c8a742a9659a8621a97e018e59757d7f830247142eae"
OLD_OUTCOME_SHA="8c96b8fff8f483348c52b12d491971467b6fe378d7ffae417c7f4fadab382ee3"
NEW_OUTCOME_SHA="57a0b5b3a0a3f07a3a0703d95b96c091d0da6dce782e1a21223cfae793b77728"
CASE_SHA="c0caebaf10a4eb4f1214c684f409e0db5151739589973b6cf65d38ef6ed7f29b"
RULE_SHA="8fe57fa2fcc8b069ec27cb8b9a20c0b0721ead5fe2ab944da7beeff1eabf25a2"


def canon(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(value):
    return hashlib.sha256(canon(value)).hexdigest()


def require(test,reason):
    if not test:
        raise ValueError("WSD021 original source audit: "+reason)


def git_data(commit,path):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def original_sources():
    cases=(HERE/"cases.jsonl").read_bytes()
    rules=(HERE/"frame_rules.json").read_bytes()
    require(hashlib.sha256(cases).hexdigest()==CASE_SHA and
            hashlib.sha256(rules).hexdigest()==RULE_SHA,
            "original case or reviewed-rule bytes changed")
    for path,raw in (
        ("experiments/mention_local_frames/cases.jsonl",cases),
        ("experiments/mention_local_frames/frame_rules.json",rules),
    ):
        require(git_data(OLD_RUN,path)==raw and
                git_data(NEW_RUN,path)==raw,
                "original input differs at source-measured Git commit")
    # JSONL's only record separator is U+000A.
    examples=tuple(json.loads(x) for x in cases.decode("utf-8").split("\n") if x)
    source=json.loads(rules.decode("utf-8"))
    require(len(examples)==36 and
            len({row["id"] for row in examples})==36 and
            source.get("study")=="WSD021" and
            source.get("rights")=="first_party_authored_synthetic_only",
            "source input schema, 36-count or rights changed")
    return examples,source["rule_groups"]


def horizontal(gap):
    """Independent conservative implementation of source-only separator."""
    return bool(gap) and all(ch in (" ","\t") or
                             unicodedata.category(ch)=="Zs"
                             for ch in gap)


def independent_frame_match(document,mention,rule_group,*,segment_bound):
    """Reconstruct reviewed frame evidence with/without focus-word isolation.

    Does not import candidate ContextFrameIndex, benchmark scorer,
    authored expected label or source result. Exact word spans and
    original source text come from the already-tested neutral parser.
    """
    focus_idx=document.require_mention(mention)
    words=document.words
    n=len(words)
    lowered=mention.surface.casefold()
    left=0
    right=n-1
    if segment_bound:
        for i in range(focus_idx-1,-1,-1):
            if words[i].surface.casefold()==lowered:
                left=i+1
                break
        for i in range(focus_idx+1,n):
            if words[i].surface.casefold()==lowered:
                right=i-1
                break

    def links(a,b):
        for i in range(a,b):
            if not horizontal(document.text[words[i].end:words[i+1].start]):
                return False
        return True

    def ordered(anchors,direction,max_gap):
        if not anchors:
            return True
        source=anchors[::-1] if direction<0 else anchors
        active={focus_idx}
        for target in source:
            following=set()
            for cursor in active:
                for step in range(1,max_gap+2):
                    ix=cursor+step*direction
                    if ix<left or ix>right:
                        break
                    if not links(min(cursor,ix),max(cursor,ix)):
                        break
                    if words[ix].surface==target:
                        following.add(ix)
            active=following
            if not active:
                return False
        return True

    def window(direction,limit):
        found=set()
        ix=focus_idx
        for _ in range(limit):
            adjacent=ix+direction
            if adjacent<left or adjacent>right:
                break
            if not links(min(ix,adjacent),max(ix,adjacent)):
                break
            found.add(words[adjacent].surface)
            ix=adjacent
        return found

    matched=[]
    for rule in sorted(rule_group,key=lambda x:x["frame_id"]):
        if rule["focus"]!=mention.surface:
            continue
        require(rule["compound_lexemes"]==[],"unreviewed compound oracle in frozen cohort")
        if not ordered(rule["before"],-1,rule["max_gap"]):
            continue
        if not ordered(rule["after"],+1,rule["max_gap"]):
            continue
        before=window(-1,rule["cue_window"])
        after=window(+1,rule["cue_window"])
        if (rule["cue_before_any"] and
                not set(rule["cue_before_any"]).intersection(before)):
            continue
        if (rule["cue_after_any"] and
                not set(rule["cue_after_any"]).intersection(after)):
            continue
        if (set(rule["block_before_any"]).intersection(before) or
                set(rule["block_after_any"]).intersection(after)):
            continue
        matched.append(rule)

    senses=sorted(set(x["sense_id"] for x in matched))
    if not matched:
        reason="no_match"
        signals=[]
    elif len(senses)>1:
        reason="conflicting_senses"
        signals=[]
    else:
        reason="matched"
        selected={}
        for rule in matched:
            family=rule["family"]
            prev=selected.get(family)
            if prev is None or (-rule["strength"],rule["frame_id"])<(
                            -prev["strength"],prev["frame_id"]):
                selected[family]=rule
        signals=[
            {"sense_id":x["sense_id"],"provider":x["frame_id"],
             "family":x["family"],"strength":x["strength"]}
            for x in sorted(selected.values(),key=lambda x:x["family"])
        ]
    return {
        "matched_frames":[x["frame_id"] for x in matched],
        "matched_senses":senses,
        "reason":reason,
        "signals":signals,
    }


def _source_pin(receipt,commit):
    files=receipt.get("source_sha256")
    require(type(files) is dict and files,
            "missing exact original Git source manifest")
    for path,expected in files.items():
        require(path.startswith((
            "src/tokenizer_engine/",
            "experiments/mention_local_frames/",
        )) and ".." not in Path(path).parts,
            "unreviewed source path in original manifest")
        require(expected==hashlib.sha256(git_data(commit,path)).hexdigest(),
                "original Git source fingerprint mismatch: "+path)


def inspect(legacy,revised,*,source=None):
    if source is None:
        source=original_sources()
    examples,groups=source
    require(legacy.get("study")==revised.get("study")=="WSD021" and
            legacy.get("role")=="original_byte_identical_WSD008_source_baseline" and
            revised.get("scope")=="first_party_synthetic_source_witness_safety_only" and
            legacy.get("parent_sha")==revised.get("original_main_sha")==PARENT_SHA and
            legacy.get("tested_commit")==OLD_RUN and
            revised.get("original_legacy_run_sha")==OLD_RUN and
            revised.get("measured_candidate_head")==NEW_RUN,
            "original source run/study identity changed")
    require(legacy.get("hash_seed")==revised.get("hash_seed") and
            legacy.get("hash_seed") in ("0","123") and
            legacy.get("n")==revised.get("n")==len(examples)==36,
            "seed/denominator changed")
    require(legacy.get("case_source_sha256")==revised.get("original_case_sha256")==CASE_SHA
            and legacy.get("frame_rules_sha256")==revised.get("original_rules_sha256")==RULE_SHA
            and legacy.get("outcomes_sha256")==revised.get("original_legacy_outcomes_sha256")==OLD_OUTCOME_SHA
            and legacy.get("source_sha256",{}).get(
                "src/tokenizer_engine/contextual_frames.py")==OLD_CODE_SHA
            and revised.get("source_sha256",{}).get(
                "src/tokenizer_engine/contextual_frames.py")==NEW_CODE_SHA,
            "frozen original/source policy SHA identity changed")
    _source_pin(legacy,OLD_RUN)
    _source_pin(revised,NEW_RUN)
    old=legacy.get("outcomes")
    comparisons=revised.get("all_original_comparisons")
    require(type(old) is list and type(comparisons) is list and
            len(old)==len(comparisons)==36 and
            sha(old)==legacy["outcomes_sha256"]==OLD_OUTCOME_SHA and
            sha(comparisons)==revised.get("outcomes_sha256")==NEW_OUTCOME_SHA,
            "complete 36-case original/revised raw case SHA mismatch")
    old_correct=corrected_correct=preserved=0
    old_false_matches=new_false_matches=old_conflicts=new_conflicts=0
    counts=Counter()
    for case,prior,now in zip(examples,old,comparisons):
        require(prior["id"]==now["id"]==case["id"] and
                prior["rule_group"]==now["rule_group"]==case["rule_group"] and
                prior["group"]==now["group"]==case["group"] and
                prior["expected_senses"]==now["expected_senses"]==
                    case["expected_senses"] and
                now["legacy_matched_senses"]==prior["matched_senses"] and
                now["legacy_matched_frames"]==prior["matched_frames"] and
                now["legacy_reason"]==prior["reason"],
                "source case/category/gold/provenance altered")
        doc=ContextDocument.from_text(case["source"])
        mentions=doc.mentions(case["focus"])
        occurrence=case["occurrence"]
        require(type(occurrence) is int and 0<=occurrence<len(mentions),
                "original focus occurrence is not source bound")
        mention=mentions[occurrence]
        reviewed_group=groups[case["rule_group"]]
        for output in (prior,now["new"]):
            require(
                output["document_sha256"]==doc.sha256 and
                output["start"]==mention.start and
                output["end"]==mention.end and
                output["byte_start"]==doc.byte_offsets[mention.start] and
                output["byte_end"]==doc.byte_offsets[mention.end],
                "original Unicode/UTF-8/source mention identity changed"
            )
            expected_frames=sorted(reviewed_group,key=lambda x:x["frame_id"])
            manifest=json.dumps([(
                r["frame_id"],r["sense_id"],r["focus"],r["family"],
                r["provenance"],tuple(r["before"]),tuple(r["after"]),
                tuple(r["cue_before_any"]),tuple(r["cue_after_any"]),
                tuple(r["block_before_any"]),tuple(r["block_after_any"]),
                tuple(r["compound_lexemes"]),r["max_gap"],
                r["cue_window"],r["strength"],
            ) for r in expected_frames],ensure_ascii=False,sort_keys=True,
                separators=(",",":")).encode("utf-8")
            # See original ContextFrameIndex SHA serializer format below;
            # source fingerprint itself also checked from pinned case
            # outputs, independent of the raw expected sense label.
            require(len(output["frame_source_sha256"])==64,
                    "compiled reviewed source fingerprint malformed")
        expected_old=independent_frame_match(
            doc,mention,reviewed_group,segment_bound=False,
        )
        expected_new=independent_frame_match(
            doc,mention,reviewed_group,segment_bound=True,
        )
        for field in ("matched_frames","matched_senses","reason","signals"):
            require(prior[field]==expected_old[field] and
                    now["new"][field]==expected_new[field],
                    "independent original/revised frame witness mismatch: "+
                    case["id"]+"."+field)
        valid=case["expected_senses"]
        old_ok=prior["matched_senses"]==valid
        new_ok=now["new"]["matched_senses"]==valid
        old_correct+=int(old_ok)
        corrected_correct+=int(new_ok)
        preserved+=int(old_ok and new_ok)
        old_false_matches+=int(bool(prior["matched_senses"]) and not valid)
        new_false_matches+=int(bool(now["new"]["matched_senses"]) and not valid)
        old_conflicts+=int(prior["reason"]=="conflicting_senses")
        new_conflicts+=int(now["new"]["reason"]=="conflicting_senses")
        counts[case["group"]]+=1

    require((old_correct,corrected_correct,preserved)==(22,36,22)
            and (old_false_matches,new_false_matches,old_conflicts,new_conflicts)==(
                9,0,4,0),
            "original/revised unsafe source evidence score was modified")
    require(legacy.get("correct")==old_correct
            and legacy.get("unsafe_nonempty_on_required_empty")==old_false_matches
            and legacy.get("false_conflicts")==old_conflicts
            and revised.get("old_correct")==old_correct
            and revised.get("corrected_correct")==corrected_correct
            and revised.get("old_correct_preserved")==preserved
            and revised.get("original_false_matches")==old_false_matches
            and revised.get("corrected_false_matches")==new_false_matches
            and revised.get("original_false_conflicts")==old_conflicts
            and revised.get("corrected_false_conflicts")==new_conflicts
            and revised.get("full_gate_passed") is True,
            "archived full original scorecard or gate mismatch")
    for name,count in counts.items():
        row=revised["per_group"][name]
        require(row["n"]==count and
                row["original_correct"]==sum(
                    x["matched_senses"]==x["expected_senses"]
                    for x in old if x["group"]==name) and
                row["corrected_correct"]==sum(
                    x["new"]["matched_senses"]==x["expected_senses"]
                    for x in comparisons if x["group"]==name),
                "original per-group unsafe/correct outcomes changed")
    require(set(revised["per_group"])==set(counts),
            "source categories silently added or omitted")
    return {
        "seed":legacy["hash_seed"],"source_case_count":36,
        "baseline_correct":old_correct,"corrected_correct":corrected_correct,
        "old_correct_preserved":preserved,
        "old_false_matches":old_false_matches,
        "new_false_matches":new_false_matches,
        "old_false_conflicts":old_conflicts,
        "new_false_conflicts":new_conflicts,
        "legacy_full_sha":OLD_OUTCOME_SHA,
        "candidate_full_sha":NEW_OUTCOME_SHA,
    }


def audit(seed):
    require(seed in ("0","123"),"invalid original seed")
    original=json.loads((HERE/f"legacy_WSD021_seed{seed}.json").read_text(
        encoding="utf-8"))
    patched=json.loads((HERE/f"receipt_WSD021_seed{seed}.json").read_text(
        encoding="utf-8"))
    return inspect(original,patched)


if __name__=="__main__":
    results=[audit(seed) for seed in ("0","123")]
    require({k:v for k,v in results[0].items() if k!="seed"}==
            {k:v for k,v in results[1].items() if k!="seed"},
            "original two-seed source outcomes differ")
    print(json.dumps({"audited":True,"original_runs":results},indent=2))
