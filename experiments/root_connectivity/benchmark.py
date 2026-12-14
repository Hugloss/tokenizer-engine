"""EXP010 preregistered fictional graph and cluster-CI feasibility benchmark."""

import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import platform

from connectivity import audit_connectivity, cluster_bootstrap_delta
from preflight import (AuditedWord, ReviewedWord, certify,
                       paired_bootstrap_delta)


SCENARIOS = ("separated", "chain", "star", "singletons")


def row(identifier, roots, formation="compound"):
    text = "fictional_" + identifier
    cuts = (len(text) // 2,) if formation == "compound" else ()
    return ReviewedWord(identifier, text, tuple(roots), cuts, formation)


def make_scenario(name):
    words = []
    if name == "separated":
        for k in range(30):
            roots = tuple(f"cluster-{k:02d}-root-{i}" for i in range(3))
            for i in range(12):
                words.append(row(f"block-{k:02d}-{i:02d}", (roots[i % 3], roots[(i + 1) % 3])))
            for i in range(2):
                words.append(row(f"control-{k:02d}-{i:02d}", (roots[i],), "root"))
    elif name == "chain":
        for i in range(239):
            words.append(row(f"chain-{i:03d}", (f"chain-root-{i:03d}", f"chain-root-{i+1:03d}")))
        for i in range(10):
            words.append(row(f"chain-control-{i:03d}", (f"chain-root-{i*20:03d}",), "root"))
    elif name == "star":
        for i in range(100):
            words.append(row(f"star-{i:03d}", ("hub-root", f"leaf-{i:03d}")))
        for i in range(10):
            words.append(row(f"star-control-{i:03d}", (f"leaf-{i*10:03d}",), "root"))
    elif name == "singletons":
        for i in range(100):
            words.append(row(f"single-{i:03d}", (f"unique-root-{i:03d}",), "root"))
    else:
        raise ValueError("unsupported preregistered scenario")
    return tuple(words)


def make_effects(correlated: bool):
    rows = []
    a, b = {}, {}
    for cluster in range(24):
        for j in range(10):
            key = f"fictional-{cluster:02d}-{j:02d}"
            rows.append(AuditedWord(key, key, (f"root-{cluster:02d}",),
                                    (3,), "compound", (key,)))
            a_wins = cluster % 2 == 0 if correlated else j % 2 == 0
            a[key] = (3,) if a_wins else ()
            b[key] = () if a_wins else (3,)
    return tuple(rows), a, b


def experiment():
    graph_cases = {}
    for scenario in SCENARIOS:
        words = make_scenario(scenario)
        component = audit_connectivity(words)
        original = certify(words)
        counts = {bucket: {"word_surfaces": len(original.cohorts[bucket]),
                           "compounds": original.cohort_formation_counts[bucket].get("compound", 0),
                           "root_controls": original.cohort_formation_counts[bucket].get("root", 0)}
                  for bucket in ("train", "validation", "test")}
        graph_cases[scenario] = {
            "fictional_only": True,
            "source_rows": len(words),
            "root_hash": {
                "assigned": sum(len(v) for v in original.cohorts.values()),
                "excluded": len(original.exclusions),
                "cohorts": counts,
                "strict_primary_eligible": original.strict_root_qualified,
            },
            "connected_component_assignment": {
                "assigned_source_rows": sum(len(v) for v in component.assigned_sources.values()),
                "components": len(component.components),
                "largest_component_word_share": component.largest_component_word_share,
                "nonempty_three_way_structurally_possible": component.no_exclusion_three_way_possible,
                "actual_cohorts": component.by_bucket,
                "exploratory_qualified": component.hashed_assignment_qualified,
            },
            "reviewed_fixture_manifest_sha256": component.input_manifest_sha256,
        }
        if graph_cases[scenario]["connected_component_assignment"]["assigned_source_rows"] != len(words):
            raise AssertionError("connected graph dropped source rows")
    uncertainty = {}
    for name, correlated in (("shared_root_cluster_effect", True),
                             ("within_root_cluster_balanced_control", False)):
        rows, a, b = make_effects(correlated)
        root_cluster = cluster_bootstrap_delta(rows, a, b,
                                               seed=1011, repetitions=2000)
        naive_words = paired_bootstrap_delta(rows, a, b,
                                             seed=1011, repetitions=2000)
        uncertainty[name] = {"synthetic_only": True,
                             "root_cluster": root_cluster,
                             "word_iid": naive_words,
                             "cluster_ci_width": root_cluster["ci95_high"] - root_cluster["ci95_low"],
                             "word_ci_width": naive_words["ci95_high"] - naive_words["ci95_low"]}
    return {"experiment": "010", "synthetic_only": True,
            "model_fits": 0, "real_dataset_rows": 0,
            "source_gates": "publisher_original_and_training_rights_not_verified",
            "graph_cases": graph_cases, "uncertainty": uncertainty}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if len(args.source_commit) != 40 or any(c not in "0123456789abcdef" for c in args.source_commit):
        raise RuntimeError("immutable source SHA is required")
    if args.output.exists():
        raise RuntimeError("receipt already exists; never overwrite it")
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 2:
        raise RuntimeError("run EXP010 on exactly two CPU cores")
    import connectivity
    import preflight
    paths = (Path(__file__), Path(connectivity.__file__), Path(preflight.__file__))
    source_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    result = experiment()
    if source_hashes != {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}:
        raise RuntimeError("source changed while evaluating")
    receipt = {"source_commit": args.source_commit,
               "source_sha256": source_hashes,
               "python": platform.python_version(),
               "cpu_affinity": affinity,
               "result": result}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"n_scenarios": len(result["graph_cases"]),
                      "n_effect_conditions": len(result["uncertainty"]),
                      "source_commit": args.source_commit}, sort_keys=True))


if __name__ == "__main__":
    main()
