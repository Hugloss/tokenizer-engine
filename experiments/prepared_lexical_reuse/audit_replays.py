"""Independently verify every unplanned EXP031 repeat against exact Git code.

Each raw repeat receives its *actual* source commit; no relabeling, source
substitution or median-only summary is accepted. Original audit.inspect()
validates all raw timing triples and callback/equality controls.
"""

import hashlib
import json
from pathlib import Path
import sys

from audit import EXPECTED_CANDIDATE, SOURCES, inspect, pinned_file


EXPECTED_RUNS = {
    49333477234: "502dc346eef40129bb0d02b3662744e0c95e5a7d",
    49333552446: "7597c9923f61df561dd61e041237f7d6d568b841",
    49333611397: "f4d10d4537d50f2215f93b43a97b981ebbeb7c35",
    49333739966: "fbc275f7d6e0ca1bac04edaa3cd9e3cf28290525",
    49333850224: "bfda2eb8063b9d7755f1b7b283385e7499b55144",
    49333906989: "f6dfd284e78b10b2611158cc2039955daeaa051f",
}


def audit_replays_object(data):
    if (type(data) is not dict or data.get("schema_version") != 1
            or data.get("study") != "EXP031"
            or data.get("original_baseline_run_url")
               != "https://github.com/Hugloss/tokenizer-engine/actions/runs/49332902449"):
        raise ValueError("Invalid frozen original replay index")
    raw = data.get("unplanned_replays")
    if type(raw) is not list or len(raw) != len(EXPECTED_RUNS):
        raise ValueError("Missing or fabricated original unplanned replay")
    source_hashes = data.get("frozen_original_candidate_source_sha256")
    if type(source_hashes) is not dict or set(source_hashes) != set(SOURCES):
        raise ValueError("Missing complete original source hashes")
    for key,path in SOURCES.items():
        if source_hashes[key] != hashlib.sha256(
                pinned_file(EXPECTED_CANDIDATE,path)).hexdigest():
            raise ValueError("Original source hash mismatch")
    checks = 0
    findings = []
    for item,(run_id,commit) in zip(raw,EXPECTED_RUNS.items()):
        if (type(item) is not dict or set(item) != {"run_id","run_url","receipt"}
                or item.get("run_id") != run_id
                or item.get("run_url")
                    != f"https://github.com/Hugloss/tokenizer-engine/actions/runs/{run_id}"):
            raise ValueError("Unplanned replay run identity or order changed")
        receipt = item["receipt"]
        if receipt.get("candidate_commit") != commit:
            raise ValueError("Original replay source commit mismatch")
        if receipt.get("source_sha256") != source_hashes:
            raise ValueError("Unplanned replay used a different source implementation")
        if receipt.get("selected_cohort_sha256") != data.get("frozen_selected_cohort_sha256"):
            raise ValueError("Unplanned replay cohort changed")
        result = inspect(receipt,expected_commit=commit)
        if result["complete_public_equalities"] != 440:
            raise ValueError("Incomplete original replay exact equality count")
        checks += result["raw_timing_samples"]
        findings.append({
            "run_id":run_id,
            "source_commit":commit,
            "performance_guard":bool(receipt["passes_frozen_reuse_guard"]),
            "four_original_speedups":[s["source_reuse_speedup"]
                                      for s in receipt["scenarios"]],
        })
    return {
        "original_unplanned_replays":len(raw),
        "replay_raw_timing_samples":checks,
        "replay_complete_public_equalities":len(raw)*440,
        "all_replay_guards_passed":all(
            row["performance_guard"] for row in findings
        ),
        "original_source_hashes_identical":True,
        "replay_findings":findings,
    }


def audit_replays(path):
    return audit_replays_object(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory=Path(__file__).resolve().parent
    print(json.dumps(audit_replays(directory / "REPLAYS_031.json"),
                     indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
