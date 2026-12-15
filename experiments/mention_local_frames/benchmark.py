"""WSD021 fixed 36-case original-vs-source-local frame evidence comparison.

Original WSD008 source and both complete original seeded receipts are
archived. No lexical sense gold, rule or threshold enters the matcher;
the authored expectations are used only for *post-hoc scoring* of a
predeclared source boundary, not for learning a Swedish WSD model.
"""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform

from experiments.mention_local_frames.baseline import (
    HERE, PARENT_SHA, ROOT, canonical, predict, read_source, sha,
)

OLD_OUTCOMES_SHA="8c96b8fff8f483348c52b12d491971467b6fe378d7ffae417c7f4fadab382ee3"
OLD_FRAMES_CODE_SHA="fe4b32b8fde80d41d06351d47e229615db8a44418f406ca23af747dbb78693f0"
FROZEN_CASE_SHA="c0caebaf10a4eb4f1214c684f409e0db5151739589973b6cf65d38ef6ed7f29b"
FROZEN_RULES_SHA="8fe57fa2fcc8b069ec27cb8b9a20c0b0721ead5fe2ab944da7beeff1eabf25a2"
NEW_SOURCE_FILES=(
    "src/tokenizer_engine/contextual_frames.py",
    "src/tokenizer_engine/source_gaps.py",
    "experiments/mention_local_frames/baseline.py",
    "experiments/mention_local_frames/benchmark.py",
    "experiments/mention_local_frames/PROTOCOL_WSD021.md",
    "experiments/mention_local_frames/frame_rules.json",
    "experiments/mention_local_frames/cases.jsonl",
)


def run():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in ("0","123"):
        raise RuntimeError("WSD021 original-receipt comparison requires seed 0/123")
    cases,groups=read_source()
    legacy=json.loads((HERE/f"legacy_WSD021_seed{seed}.json").read_text(
        encoding="utf-8"))
    if (legacy["study"]!="WSD021"
            or legacy["role"]!="original_byte_identical_WSD008_source_baseline"
            or legacy["n"]!=36 or legacy["hash_seed"]!=seed
            or legacy["parent_sha"]!=PARENT_SHA
            or legacy["source_sha256"]["src/tokenizer_engine/contextual_frames.py"]!=OLD_FRAMES_CODE_SHA
            or legacy["outcomes_sha256"]!=OLD_OUTCOMES_SHA
            or sha(legacy["outcomes"])!=OLD_OUTCOMES_SHA
            or legacy["case_source_sha256"]!=FROZEN_CASE_SHA
            or legacy["frame_rules_sha256"]!=FROZEN_RULES_SHA):
        raise ValueError("Original exact-source WSD008 legacy receipt differs")
    if (hashlib.sha256((HERE/"cases.jsonl").read_bytes()).hexdigest()!=FROZEN_CASE_SHA
            or hashlib.sha256((HERE/"frame_rules.json").read_bytes()).hexdigest()!=FROZEN_RULES_SHA):
        raise ValueError("Original preregistered WSD021 source/cases modified")

    outputs=[]
    for case,prior in zip(cases,legacy["outcomes"]):
        fresh=predict(case["source"],case["focus"],case["occurrence"],
                      groups[case["rule_group"]])
        if (case["id"]!=prior["id"] or
                case["rule_group"]!=prior["rule_group"] or
                case["group"]!=prior["group"] or
                case["expected_senses"]!=prior["expected_senses"]):
            raise ValueError("Original exact case/group/gold identity changed")
        for field in ("document_sha256","frame_source_sha256",
                      "start","end","byte_start","byte_end"):
            if fresh[field]!=prior[field]:
                raise ValueError("Original source/Unicode/UTF-8 mention changed: "+case["id"])
        outputs.append({
            "id":case["id"],"rule_group":case["rule_group"],
            "group":case["group"],"expected_senses":case["expected_senses"],
            "legacy_matched_senses":prior["matched_senses"],
            "legacy_matched_frames":prior["matched_frames"],
            "legacy_reason":prior["reason"],
            "new":fresh,
        })
    total=len(outputs)
    corrected=sum(x["new"]["matched_senses"]==x["expected_senses"] for x in outputs)
    original_correct=sum(x["legacy_matched_senses"]==x["expected_senses"] for x in outputs)
    preserved=sum(x["new"]["matched_senses"]==x["legacy_matched_senses"]
                  for x in outputs if x["legacy_matched_senses"]==x["expected_senses"])
    false_positive=sum(bool(x["new"]["matched_senses"]) and not x["expected_senses"]
                       for x in outputs)
    conflicts=sum(x["new"]["reason"]=="conflicting_senses" for x in outputs)
    category=Counter(x["group"] for x in outputs)
    per_group={
        name:{
            "n":count,
            "original_correct":sum(x["legacy_matched_senses"]==x["expected_senses"]
                                    for x in outputs if x["group"]==name),
            "corrected_correct":sum(x["new"]["matched_senses"]==x["expected_senses"]
                                    for x in outputs if x["group"]==name),
            "original_false_conflicts":sum(x["legacy_reason"]=="conflicting_senses"
                                            for x in outputs if x["group"]==name),
            "corrected_false_conflicts":sum(x["new"]["reason"]=="conflicting_senses"
                                             for x in outputs if x["group"]==name),
        }
        for name,count in sorted(category.items())
    }
    return {
        "study":"WSD021", "scope":"first_party_synthetic_source_witness_safety_only",
        "original_main_sha":PARENT_SHA,
        "original_legacy_run_sha":legacy["tested_commit"],
        "original_legacy_outcomes_sha256":OLD_OUTCOMES_SHA,
        "original_case_sha256":FROZEN_CASE_SHA,
        "original_rules_sha256":FROZEN_RULES_SHA,
        "measured_candidate_head":os.environ.get("GITHUB_SHA","unverified_local"),
        "python":platform.python_version(),"hash_seed":seed,
        "n":total,"old_correct":original_correct,
        "corrected_correct":corrected,
        "old_correct_preserved":preserved,
        "original_false_conflicts":legacy["false_conflicts"],
        "corrected_false_conflicts":conflicts,
        "original_false_matches":legacy["unsafe_nonempty_on_required_empty"],
        "corrected_false_matches":false_positive,
        "per_group":per_group,
        "full_gate_passed":(
            corrected==total and preserved==legacy["correct"]
            and false_positive==0 and conflicts==0
        ),
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in NEW_SOURCE_FILES
        },
        "all_original_comparisons":outputs,
        "outcomes_sha256":sha(outputs),
    }


if __name__=="__main__":
    d=run()
    print("WSD021_CANDIDATE_JSON="+canonical(d).decode("utf-8"),flush=True)
    for k,v in d["per_group"].items():
        print(f'{k}: n={v["n"]}; original {v["original_correct"]}; '
              f'corrected {v["corrected_correct"]}')
    print("Original WSD021 preregistered gate:",d["full_gate_passed"])
