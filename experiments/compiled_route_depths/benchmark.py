"""EXP023 genuine SentencePiece BPE/Unigram compiled-route cost benchmark.

Sources and model-training recipe are reused verbatim from EXP019/EXP021.
There is no Swedish gold, causal model inference or new pretrained tokenizer.
Run only with two CPU affinity cores and PYTHONHASHSEED=0.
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

from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.route_session import RouteReuseSession
from tokenizer_engine.compiled_route_depths import compile_route_depths

REFERENCE = ROOT / "experiments/real_codec_routing/benchmark.py"
spec = importlib.util.spec_from_file_location("exp021_fixture", REFERENCE)
reference = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(reference)

FAMILIES = ("bpe", "unigram")
SCENARIOS = ("repeat_k1_3_8_16", "cold_k3")
TRIALS = 9
SOURCES = (
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/route_session.py",
    "src/tokenizer_engine/compiled_route_depths.py",
    "experiments/route_session/benchmark.py",
    "experiments/real_codec_routing/benchmark.py",
    "experiments/compiled_route_depths/benchmark.py",
)


def _model_canonical_sha(model):
    """Distinguish mutable path metadata from the learned model parameters."""
    from sentencepiece import sentencepiece_model_pb2
    proto = sentencepiece_model_pb2.ModelProto()
    proto.ParseFromString(model.read_bytes())
    # EXP014 diagnosed these two per-run volatile path fields.
    proto.trainer_spec.ClearField("input")
    proto.trainer_spec.ClearField("model_prefix")
    return hashlib.sha256(proto.SerializeToString(deterministic=True)).hexdigest()


class CountingCodec:
    def __init__(self, processor):
        self.processor = processor
        self.encode_calls = 0
        self.decode_calls = 0

    def encode(self, text):
        self.encode_calls += 1
        return self.processor.encode(text, out_type=int)

    def decode(self, ids):
        self.decode_calls += 1
        return self.processor.decode(ids)


def selected_decisions(entries, scenario):
    if scenario == SCENARIOS[0]:
        return entries
    if scenario == SCENARIOS[1]:
        return reference.reference.selected_decisions(entries, 1)
    raise ValueError("unknown scenario")


def run_arm(selected, processor, *, arm, collect=False):
    """Measure only routing (not lexical split, training or evidence digest)."""
    codec = CountingCodec(processor)
    routes = [] if collect else None
    selected_outcomes = Counter()
    candidate_outcomes = Counter()
    token_savings = logical_encode = logical_decode = 0
    calls = 0
    for word, decisions in selected:
        if arm == "compiled":
            # The source decisions were already materialized once in EXP019.
            # Their original reference is stored here, no new lexical analysis.
            from tokenizer_engine.compound_snapshot import CompoundSnapshot
            from hashlib import sha256
            from dataclasses import replace
            # Reconstruct a validated immutable snapshot from a prebuilt full
            # lexical decision, never rerun any lexical scanner.
            complete = decisions[-1]
            snapshot = CompoundSnapshot(
                word, sha256(word.encode("utf-8")).hexdigest(),
                complete, complete.alternatives,
            )
            lengths = (1, 3, 8, 16) if len(decisions) == 4 else (3,)
            plan = compile_route_depths(
                snapshot, codec.encode, codec.decode, depths=lengths)
            output = (plan.route(k) for k in lengths)
        elif arm == "session":
            session = RouteReuseSession(word, codec.encode, codec.decode)
            output = (session.route(d) for d in decisions)
        elif arm == "direct":
            output = (route_decision(d, codec.encode, codec.decode) for d in decisions)
        else:
            raise ValueError("unknown arm")

        for route in output:
            calls += 1
            if route.word != word:
                raise AssertionError("word/codec scope violated")
            logical_encode += route.encoder_calls
            logical_decode += route.decoder_calls
            token_savings += route.saved_tokens
            selected_outcomes[route.source] += 1
            for candidate in route.candidates:
                candidate_outcomes[candidate.outcome] += 1
            if collect:
                if processor.decode(list(route.ids)).encode("utf-8") != word.encode("utf-8"):
                    raise AssertionError("selected IDs do not decode to original bytes")
                routes.append(route)

    info = {
        "arm": arm, "route_calls": calls,
        "physical_encoder": codec.encode_calls,
        "physical_decoder": codec.decode_calls,
        "logical_encoder": logical_encode,
        "logical_decoder": logical_decode,
        "tokens_saved": token_savings,
        "selected": dict(sorted(selected_outcomes.items())),
        "candidate_outcomes": dict(sorted(candidate_outcomes.items())),
    }
    if collect:
        h = hashlib.sha256()
        for route in routes:
            h.update(json.dumps(reference.reference.route_signature(route),
                                separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
            h.update(b"\n")
        info["route_signature_sha256"] = h.hexdigest()
        info["exact_routes"] = len(routes)
        info["routes"] = routes
    return info


def check_parity(selected, processor, scenario):
    arms = ("direct", "session", "compiled") if scenario == SCENARIOS[0] else ("direct", "compiled")
    outputs = {arm: run_arm(selected, processor, arm=arm, collect=True) for arm in arms}
    first = outputs["direct"]
    for arm, result in outputs.items():
        if first["routes"] != result["routes"]:
            raise AssertionError("complete per-depth CompoundTokenRoute parity failed: " + arm)
        for key in ("route_calls", "logical_encoder", "logical_decoder",
                    "tokens_saved", "selected", "candidate_outcomes",
                    "route_signature_sha256", "exact_routes"):
            if first[key] != result[key]:
                raise AssertionError("public route output not equal: " + key)
        if result["physical_encoder"] > first["physical_encoder"] or result["physical_decoder"] > first["physical_decoder"]:
            raise AssertionError("compiled/session physical calls exceeded baseline")
    expected = len(selected) * (4 if scenario == SCENARIOS[0] else 1)
    if first["exact_routes"] != expected:
        raise AssertionError("expected route coverage missing")
    return {arm: {k: v for k, v in o.items() if k != "routes"} for arm, o in outputs.items()}


def scenario(entries, processor, name):
    selected = selected_decisions(entries, name)
    preflight = check_parity(selected, processor, name)
    arms = tuple(preflight)
    observations = []
    gc.collect()
    for pair in range(TRIALS):
        order = list(arms[pair % len(arms):] + arms[:pair % len(arms)])
        results = {}
        for arm in order:
            started = time.perf_counter_ns()
            checked = run_arm(selected, processor, arm=arm, collect=False)
            elapsed_ns = time.perf_counter_ns() - started
            if checked["route_calls"] != preflight["direct"]["route_calls"] or checked["tokens_saved"] != preflight["direct"]["tokens_saved"]:
                raise AssertionError("timed route workload changed")
            results[arm + "_ns"] = elapsed_ns
        observations.append({"pair": pair, "order": order, **results})
        gc.collect()
    medians = {arm + "_ns": statistics.median(row[arm + "_ns"] for row in observations)
               for arm in arms}
    return {
        "name": name, "arms": list(arms),
        "decisions_per_arm": len(selected) * len(selected[0][1]),
        "preflight": preflight, "timings": observations,
        "timings_sha256": hashlib.sha256(json.dumps(
            observations, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "median_ns": medians,
        "direct_over_compiled": medians["direct_ns"] / medians["compiled_ns"],
        "direct_over_session": (medians["direct_ns"] / medians["session_ns"]
                               if "session_ns" in medians else None),
        "passes_1_05x_compiled_gate": medians["direct_ns"] / medians["compiled_ns"] > 1.05,
    }


def run():
    if not hasattr(os, "sched_setaffinity") or not hasattr(os, "sched_getaffinity"):
        raise RuntimeError("two-CPU affinity not supported")
    available = sorted(os.sched_getaffinity(0))
    if len(available) < 2:
        raise RuntimeError("two available cores required")
    cpu = available[:2]
    os.sched_setaffinity(0, cpu)
    if len(os.sched_getaffinity(0)) != 2 or os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("exactly two CPU affinity cores and PYTHONHASHSEED=0 required")
    entries = reference.reference.make_decisions()
    content = reference.training_data(entries)
    results = []
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp023-") as directory:
        folder = Path(directory)
        for family in FAMILIES:
            processor, model = reference.train_model(family, content, folder)
            model["canonical_model_sha256"] = _model_canonical_sha(folder / ("sp_" + family + ".model"))
            results.append({
                "model": model,
                "scenarios": [scenario(entries, processor, name) for name in SCENARIOS],
            })
    return {
        "schema_version": 1, "experiment": "EXP023",
        "environment": {
            "python": sys.version.split()[0], "sentencepiece": spm.__version__,
            "platform": platform.platform(), "hashseed": "0",
            "cpu_affinity": cpu, "timing_unit": "nanoseconds",
        },
        "workload": {
            "synthetic_source": "EXP019/EXP021 unchanged 313-word source-neutral fixture",
            "word_count": len(entries),
            "root_count": len(reference.reference.ROOTS),
            "depths": list(reference.reference.DEPTHS),
            "paired_rounds": TRIALS,
            "model_training_outside_timing": True,
            "lexical_analysis_outside_timing": True,
            "real_swedish_gold": False,
        },
        "source_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "results": results,
        "limitations": [
            "Candidate compound routes were dominated in EXP021 fixture, not real Swedish morphological gold.",
            "Cold setup must be reported even if repeated routing gains.",
            "No LM quality, causal next-byte bits-per-byte, or vLLM throughput measured.",
            "Serialized model SHA can reflect path metadata; canonical hash clears only two known path fields.",
        ],
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("never overwrite completed timing evidence")
    raw = run()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(raw, sort_keys=True, indent=2,
                                      ensure_ascii=False) + "\n", encoding="utf-8")
    for result in raw["results"]:
        for row in result["scenarios"]:
            print(json.dumps({
                "family": result["model"]["family"], "case": row["name"],
                "median_ms": {k: v / 1e6 for k, v in row["median_ns"].items()},
                "compiled_speedup": row["direct_over_compiled"],
                "session_speedup": row["direct_over_session"],
                "physical_calls": {k: (v["physical_encoder"], v["physical_decoder"])
                                   for k, v in row["preflight"].items()},
                "selected": row["preflight"]["direct"]["selected"],
                "saved_tokens": row["preflight"]["direct"]["tokens_saved"],
            }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
