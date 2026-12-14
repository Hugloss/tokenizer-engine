"""EXP024: source-faithful EXP012 trained-codec compound route competition.

Trains only on independently authored EXP008 synthetic fixture, not publisher
corpora. Evaluates actually accepted compound token paths, ordinary codec cost,
full one-shot lexical overhead and exact compiled-route parity. No LM claims.
"""
from argparse import ArgumentParser
from collections import Counter
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import sentencepiece as spm

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.compiled_route_depths import compile_route_depths

def load_source(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module

exp012 = load_source("exp012_reference", "experiments/hybrid_compounds/benchmark.py")
exp023 = load_source("exp023_reference", "experiments/compiled_route_depths/benchmark.py")

GRID = (
    ("bpe", 384, "raw"), ("bpe", 384, "hybrid"),
    ("bpe", 512, "raw"), ("bpe", 512, "hybrid"),
    ("unigram", 512, "raw"), ("unigram", 512, "hybrid"),
)
SPLITS = ("validation", "test")
DEPTHS = (1, 3, 8, 16)
TRIALS = 9
SOURCES = (
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/compiled_route_depths.py",
    "experiments/compound_lattice/fixture.py",
    "experiments/marker_free_compounds/benchmark.py",
    "experiments/hybrid_compounds/benchmark.py",
    "experiments/compiled_route_depths/benchmark.py",
    "experiments/competitive_codec_routes/benchmark.py",
)


def train(family, cap, policy, splitter, lexicon, rows, directory):
    content, exposure = exp012.mixed_training_text(rows, lexicon, splitter, policy)
    infile = directory / f"train_{family}_{cap}_{policy}.txt"
    infile.write_text(content, encoding="utf-8")
    prefix = directory / f"codec_{family}_{cap}_{policy}"
    opts = exp012.reference.options(family, cap, infile, prefix)
    spm.SentencePieceTrainer.train(**opts)
    model = prefix.with_suffix(".model")
    processor = spm.SentencePieceProcessor(model_file=str(model))
    if processor.vocab_size() > cap:
        raise AssertionError("realized tokenizer size exceeds frozen requested cap")
    meta = {
        "family": family, "requested_cap": cap, "policy": policy,
        "realized_vocab": processor.vocab_size(),
        "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
        "canonical_model_sha256": exp023._model_canonical_sha(model),
        "training_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        "exposure": exposure,
        "trainer_options": {k: v for k, v in opts.items()
                            if k not in ("input", "model_prefix")},
    }
    return processor, meta


def signature(route):
    return exp023.reference.reference.route_signature(route)


def word_evidence(rows, splitter, processor, *, family, cap, policy, split):
    records = []
    parity_hasher = hashlib.sha256()
    for row in rows:
        snapshot = prepare_compound(splitter, row.word)
        whole_ids = tuple(processor.encode(row.word, out_type=int))
        if processor.decode(list(whole_ids)).encode("utf-8") != row.word.encode("utf-8"):
            raise AssertionError("ordinary SentencePiece whole word lost bytes")

        # Frozen EXP012 minimum-of-two control. Do not repair its outcomes.
        historical = exp012.route_ids(row.word, processor, splitter)
        adaptive_ids, _, adaptive_source = historical["adaptive"]
        if processor.decode(adaptive_ids).encode("utf-8") != row.word.encode("utf-8"):
            raise AssertionError("EXP012 adaptive route lost UTF-8 bytes")
        if len(adaptive_ids) > len(whole_ids):
            raise AssertionError("EXP012 min-of-two used more IDs than whole word")

        direct = tuple(
            route_decision(snapshot.decision_top_k(k),
                           lambda surface: processor.encode(surface, out_type=int),
                           lambda ids: processor.decode(ids))
            for k in DEPTHS
        )
        plan = compile_route_depths(
            snapshot,
            lambda surface: processor.encode(surface, out_type=int),
            lambda ids: processor.decode(ids),
            depths=DEPTHS,
        )
        cached = tuple(plan.route(k) for k in DEPTHS)
        if direct != cached:
            raise AssertionError("EXP023 compiled route differs from public original router")
        for route in direct:
            if processor.decode(list(route.ids)).encode("utf-8") != row.word.encode("utf-8"):
                raise AssertionError("public route lost original UTF-8 bytes")
            parity_hasher.update(json.dumps(signature(route), separators=(",", ":"),
                                            ensure_ascii=False).encode("utf-8"))
            parity_hasher.update(b"\n")

        best1, best3, best16 = direct[0], direct[1], direct[-1]
        if (len(best16.ids) > len(best3.ids)
                or len(best3.ids) > len(best1.ids)
                or len(best1.ids) > len(whole_ids)):
            raise AssertionError("bounded route was not monotone/min-of-whole")
        counts = Counter(c.outcome for c in best16.candidates)
        records.append({
            "source_id": row.source_id, "word": row.word,
            "group": row.group, "split": split,
            "n_bytes": len(row.word.encode("utf-8")),
            "whole": len(whole_ids),
            "exp012_adaptive": len(adaptive_ids),
            "exp012_source": adaptive_source,
            "route_k1": len(best1.ids), "route_k3": len(best3.ids),
            "route_k16": len(best16.ids),
            "selected_k1": best1.source, "selected_k16": best16.source,
            "saved_k1": best1.saved_tokens,
            "saved_k16": best16.saved_tokens,
            "source_whole_protected": best16.protected_known_word,
            "candidate_outcomes": dict(sorted(counts.items())),
            "known_simplex": row.group == "known_simplex",
            "whole_exact": True, "adaptive_exact": True,
            "all_direct_compiled_equal": True,
            "all_route_decodes_exact": True,
            "plan_physical_encoder": plan.physical_encoder_calls,
            "plan_physical_decoder": plan.physical_decoder_calls,
            "unknown_whole_ids": sum(i == processor.unk_id() for i in whole_ids),
            "unknown_route_ids": sum(i == processor.unk_id() for i in best16.ids),
        })
    return records, parity_hasher.hexdigest()


def aggregate(records):
    out = {
        "n": len(records),
        "whole_tokens": sum(r["whole"] for r in records),
        "exp012_adaptive_tokens": sum(r["exp012_adaptive"] for r in records),
        "route_k1_tokens": sum(r["route_k1"] for r in records),
        "route_k3_tokens": sum(r["route_k3"] for r in records),
        "route_k16_tokens": sum(r["route_k16"] for r in records),
        "route_k1_compounds": sum(r["selected_k1"] == "compound" for r in records),
        "route_k16_compounds": sum(r["selected_k16"] == "compound" for r in records),
        "exp012_component_routes": sum(r["exp012_source"] == "components" for r in records),
        "exact_compiled_pairs": len(records) * len(DEPTHS),
        "unknown_whole_tokens": sum(r["unknown_whole_ids"] for r in records),
        "unknown_route_tokens": sum(r["unknown_route_ids"] for r in records),
        "candidate_outcomes": dict(sorted(sum(
            (Counter(r["candidate_outcomes"]) for r in records), Counter()).items())),
    }
    out["by_group"] = {
        group: {
            "n": len(rows),
            "whole": sum(r["whole"] for r in rows),
            "exp012_adaptive": sum(r["exp012_adaptive"] for r in rows),
            "route_k1": sum(r["route_k1"] for r in rows),
            "route_k3": sum(r["route_k3"] for r in rows),
            "route_k16": sum(r["route_k16"] for r in rows),
            "selected_compound": sum(r["selected_k16"] == "compound" for r in rows),
        }
        for group in sorted({r["group"] for r in records})
        for rows in [[r for r in records if r["group"] == group]]
    }
    return out


def timed_one_shot(rows, splitter, processor, arm):
    """Actual codec baseline vs one fully on-demand prepared lexical route."""
    started = time.perf_counter_ns()
    totals = 0
    exact = 0
    for row in rows:
        if arm == "codec_only":
            ids = processor.encode(row.word, out_type=int)
        elif arm == "one_shot":
            snapshot = prepare_compound(splitter, row.word)
            route = route_decision(
                snapshot.decision_top_k(3),
                lambda surface: processor.encode(surface, out_type=int),
                lambda tokens: processor.decode(tokens),
            )
            ids = list(route.ids)
        else:
            raise ValueError("invalid single-use timing arm")
        exact += processor.decode(ids).encode("utf-8") == row.word.encode("utf-8")
        totals += len(ids)
    if exact != len(rows):
        raise AssertionError("timed single-use reconstruction failed")
    return time.perf_counter_ns() - started, totals


def timed_repeated(snapshots, processor, arm):
    """Full multi-depth arm: source already prepared once, not rescanned."""
    started = time.perf_counter_ns()
    saved = 0
    for snapshot in snapshots:
        if arm == "multi_direct":
            routes = (
                route_decision(snapshot.decision_top_k(k),
                               lambda surface: processor.encode(surface, out_type=int),
                               lambda ids: processor.decode(ids))
                for k in DEPTHS
            )
        elif arm == "multi_compiled":
            plan = compile_route_depths(
                snapshot,
                lambda surface: processor.encode(surface, out_type=int),
                lambda ids: processor.decode(ids),
                depths=DEPTHS,
            )
            routes = (plan.route(k) for k in DEPTHS)
        else:
            raise ValueError("invalid repeated arm")
        for route in routes:
            saved += route.saved_tokens
    return time.perf_counter_ns() - started, saved


def timed_pairs(rows, splitter, processor, snapshot_rows, *, mode):
    arms = (("codec_only", "one_shot") if mode == "cold"
            else ("multi_direct", "multi_compiled"))
    collected = []
    for i in range(TRIALS):
        order = list(arms) if i % 2 == 0 else list(reversed(arms))
        elapsed = {}
        value = {}
        for arm in order:
            if mode == "cold":
                elapsed[arm], value[arm] = timed_one_shot(rows, splitter, processor, arm)
            else:
                elapsed[arm], value[arm] = timed_repeated(snapshot_rows, processor, arm)
        if mode == "repeat" and value[arms[0]] != value[arms[1]]:
            raise AssertionError("timed route choices differed")
        collected.append({"pair": i, "order": order,
                          "left_ns": elapsed[arms[0]], "right_ns": elapsed[arms[1]],
                          "left_tokens_or_savings": value[arms[0]],
                          "right_tokens_or_savings": value[arms[1]]})
        gc.collect()
    left = statistics.median(x["left_ns"] for x in collected)
    right = statistics.median(x["right_ns"] for x in collected)
    return {
        "name": mode, "arms": list(arms), "observations": collected,
        "observations_sha256": hashlib.sha256(json.dumps(
            collected, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "median_left_ns": left, "median_right_ns": right,
        "median_speedup_left_over_right": left / right,
        "ratio_greater_than_one": left > right,
    }


def run():
    if not hasattr(os, "sched_setaffinity") or not hasattr(os, "sched_getaffinity"):
        raise RuntimeError("two-CPU affinity support unavailable")
    cpus = sorted(os.sched_getaffinity(0))
    if len(cpus) < 2:
        raise RuntimeError("two CPU cores required")
    os.sched_setaffinity(0, cpus[:2])
    if len(os.sched_getaffinity(0)) != 2 or os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("frozen hashseed=0 and exactly two CPU affinity cores required")
    lexicon, splits = exp012.reference.make_fixture()
    if [len(splits[x]) for x in ("train", "validation", "test")] != [122, 98, 93] or len(lexicon) != 37:
        raise AssertionError("unchanged EXP008 fixture diverged from frozen counts")
    splitter = CompoundTokenizer(lexicon)
    snapshots = tuple(prepare_compound(splitter, row.word) for row in splits["test"])
    completed = []
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp024-") as dirname:
        folder = Path(dirname)
        for family, cap, policy in GRID:
            sp, model = train(family, cap, policy, splitter, lexicon, splits["train"], folder)
            split_data = {}
            rows_all = []
            for name in SPLITS:
                records, parity = word_evidence(
                    splits[name], splitter, sp,
                    family=family, cap=cap, policy=policy, split=name)
                split_data[name] = {
                    "n": len(records),
                    "route_signature_sha256": parity,
                    "stats": aggregate(records),
                }
                rows_all.extend(records)
            timings = [
                timed_pairs(splits["test"], splitter, sp, snapshots, mode="cold"),
                timed_pairs(splits["test"], splitter, sp, snapshots, mode="repeat"),
            ]
            completed.append({
                "model": model, "splits": split_data,
                "per_word": rows_all, "timings": timings,
            })
    return {
        "schema_version": 1, "experiment": "EXP024",
        "environment": {
            "python": sys.version.split()[0], "sentencepiece": spm.__version__,
            "platform": platform.platform(),
            "hashseed": "0", "cpu_affinity": sorted(os.sched_getaffinity(0)),
            "timing_unit": "nanoseconds",
        },
        "workload": {
            "source": "unchanged EXP008 authored synthetic fixture",
            "lexicon_size": len(lexicon),
            "train": len(splits["train"]), "validation": len(splits["validation"]),
            "test": len(splits["test"]),
            "model_grid": [list(x) for x in GRID],
            "depths": list(DEPTHS), "paired_rounds": TRIALS,
            "real_swedish_gold": False,
        },
        "source_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "models": completed,
        "limits": [
            "All words and lexicon weights authored, not externally annotated Swedish.",
            "EXP012 comparison is a known historical synthetic fixture, not independent test data.",
            "Cold codec-only vs one-shot includes additional lexical DP and extra decode; do not treat as matched codec inference.",
            "No LM objective, bits per byte, sentence context or production vLLM throughput.",
        ],
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("never overwrite completed evidence")
    receipt = run()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(receipt, sort_keys=True, indent=2,
                                      ensure_ascii=False) + "\n", encoding="utf-8")
    for result in receipt["models"]:
        model = result["model"]
        print(json.dumps({
            "family": model["family"], "cap": model["requested_cap"],
            "policy": model["policy"], "actual_vocab": model["realized_vocab"],
            "test": result["splits"]["test"]["stats"],
            "timings": [{"name": t["name"],
                         "median_left_ms": t["median_left_ns"] / 1e6,
                         "median_right_ms": t["median_right_ns"] / 1e6,
                         "left_over_right": t["median_speedup_left_over_right"]}
                        for t in result["timings"]],
        }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
