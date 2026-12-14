"""EXP050 frozen non-timing original cohort audit and comparison.

No publisher inputs, models, neural fits or raw external data. Results are
structural retention and disjointness, not segmentation accuracy or speedups.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform

from experiments.real_swedish.preflight import certify
from experiments.root_component_split.component_split import (
    MAX_COMPONENT_SHARE, SALT, certify_connected_components,
)
from experiments.root_component_split.fixture import authored_fixture


FROZEN_ARMS=("isolated_pairs","giant_chain")
FROZEN_THRESHOLDS={"min_compounds":25,"min_controls":10}


def _summarize_original(audit):
    n=sum(len(v) for v in audit.cohorts.values())
    reasons=dict(sorted(Counter(reason for _,reason in audit.exclusions).items()))
    return {
        "source_rows":audit.source_rows,
        "unique_surfaces":audit.unique_surfaces,
        "unique_families":audit.unique_families,
        "retained_surfaces":n,
        "excluded_source_rows":len(audit.exclusions),
        "exclusion_reasons":reasons,
        "cohort_counts":{name:len(rows) for name,rows in audit.cohorts.items()},
        "cohort_formation_counts":audit.cohort_formation_counts,
        "eligible_test_compounds":audit.eligible_test_compounds,
        "eligible_test_controls":audit.eligible_test_controls,
        "strict_root_qualified":audit.strict_root_qualified,
        "input_manifest_sha256":audit.input_manifest_sha256,
    }


def _proof_no_leakage(audit):
    root_sets={cohort:{r for row in rows for r in row.canonical_roots}
               for cohort,rows in audit.cohorts.items()}
    surf_sets={cohort:{row.surface for row in rows}
               for cohort,rows in audit.cohorts.items()}
    names=("train","validation","test")
    for i,a in enumerate(names):
        for b in names[i+1:]:
            if root_sets[a]&root_sets[b] or surf_sets[a]&surf_sets[b]:
                raise AssertionError("root/surface family leaked between cohorts")
    return True


def run(source_commit: str):
    if type(source_commit) is not str or len(source_commit)!=40 or any(
            x not in "0123456789abcdef" for x in source_commit):
        raise ValueError("exact measured Git source commit required")
    root=Path(__file__).resolve().parents[2]
    fixture_file=Path(__import__(
        "experiments.root_component_split.fixture",
        fromlist=["authored_fixture"]).__file__).resolve()
    split_file=Path(__import__(
        "experiments.root_component_split.component_split",
        fromlist=["certify_connected_components"]).__file__).resolve()
    old_file=Path(__import__(
        "experiments.real_swedish.preflight",
        fromlist=["certify"]).__file__).resolve()
    result={
        "study":"EXP050",
        "source_commit":source_commit,
        "design":"first_party_synthetic_split_feasibility_only",
        "method":"fixed_hash_connected_components",
        "salt":SALT,
        "giant_component_limit":MAX_COMPONENT_SHARE,
        "thresholds":FROZEN_THRESHOLDS,
        "python":platform.python_version(),
        "fixture_source_sha256":hashlib.sha256(fixture_file.read_bytes()).hexdigest(),
        "component_source_sha256":hashlib.sha256(split_file.read_bytes()).hexdigest(),
        "historical_exp008_source_sha256":hashlib.sha256(old_file.read_bytes()).hexdigest(),
        "arms":[],
    }
    for name in FROZEN_ARMS:
        words=authored_fixture(name)
        baseline=certify(words,**FROZEN_THRESHOLDS)
        proposed=certify_connected_components(words,**FROZEN_THRESHOLDS)
        if baseline.input_manifest_sha256!=proposed.audit.input_manifest_sha256:
            raise AssertionError("source fixture identity drift between strategies")
        if not _proof_no_leakage(baseline) or not _proof_no_leakage(proposed.audit):
            raise AssertionError("cross-cohort root leakage")
        if proposed.retained_surfaces != 360:
            raise AssertionError("source complete-retention expected in frozen toy fixture")
        if name=="isolated_pairs":
            if not proposed.audit.strict_root_qualified or not baseline.exclusions:
                raise AssertionError("isolated-pair acceptance or negative control failed")
            if proposed.audit.eligible_test_compounds<25 or proposed.audit.eligible_test_controls<10:
                raise AssertionError("frozen test support insufficient")
        else:
            if not proposed.giant_component_warning or proposed.audit.strict_root_qualified:
                raise AssertionError("giant-chain failure guard not triggered")
            if proposed.largest_component_words!=240:
                raise AssertionError("giant structural component distorted")
        word_assignments=sorted(
            (id, cohort)
            for cohort,items in proposed.audit.cohorts.items()
            for word in items for id in word.duplicate_ids
        )
        original_assignments=sorted(
            (id, cohort)
            for cohort,items in baseline.cohorts.items()
            for word in items for id in word.duplicate_ids
        )
        if len(word_assignments)!=360:
            raise AssertionError("original input IDs were silently excluded")
        root_components=tuple(
            (x.representative,x.canonical_roots,x.original_source_ids,x.cohort)
            for x in proposed.components
        )
        def digest(data):
            return hashlib.sha256(
                json.dumps(data,ensure_ascii=False,sort_keys=True,
                           separators=(",",":")).encode("utf-8")).hexdigest()
        result["arms"].append({
            "name":name,
            "original":_summarize_original(baseline),
            "connected":_summarize_original(proposed.audit),
            "connected_component_count":proposed.component_count,
            "connected_eligible_surfaces":proposed.eligible_surfaces,
            "largest_component_words":proposed.largest_component_words,
            "largest_component_fraction":proposed.largest_component_fraction,
            "giant_component_warning":proposed.giant_component_warning,
            "cohort_root_counts":dict(proposed.cohort_root_counts),
            "source_root_disjoint":True,
            "source_surface_disjoint":True,
            "component_assignments_sha256":digest(root_components),
            "original_assignments_sha256":digest(original_assignments),
            "connected_assignments_sha256":digest(word_assignments),
            "no_real_source_bytes":True,
        })
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        parser.error("original EXP050 receipt must never be overwritten")
    result=run(args.source_commit)
    output=json.dumps(result,sort_keys=True,indent=2)+"\n"
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(output,encoding="utf-8")
    print("EXP050_RECEIPT_SHA256",hashlib.sha256(output.encode("utf-8")).hexdigest())
    print("EXP050_ORIGINAL_JSON_START")
    print(output,end="")
    print("EXP050_ORIGINAL_JSON_END")


if __name__=="__main__":
    main()
