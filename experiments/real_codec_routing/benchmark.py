"""EXP021: real SentencePiece BPE/Unigram callback cost on frozen EXP019 routes.

This measures routing with actual trained SentencePiece codecs, NOT causal LM
inference or Swedish corpus quality. The frozen EXP019 fixture is imported,
not copied; models are trained on authored synthetic data in a temp directory.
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

REFERENCE = ROOT / "experiments/route_session/benchmark.py"
spec = importlib.util.spec_from_file_location("exp019_fixture", REFERENCE)
reference = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(reference)

FAMILIES = ("bpe", "unigram")
SCENARIOS = ("repeat_k1_3_8_16", "cold_k3")
TRIALS = 9
REPEATS = 16
VOCAB_SIZE = 512
SOURCES = (
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/route_session.py",
    "experiments/route_session/benchmark.py",
    "experiments/real_codec_routing/benchmark.py",
)


class CountingSentencePiece:
    """One unchanged actual C++ tokenizer codec; Python counters are observable."""

    def __init__(self, processor):
        self.processor = processor
        self.encode_calls = 0
        self.decode_calls = 0

    def encode(self, surface):
        self.encode_calls += 1
        return self.processor.encode(surface, out_type=int)

    def decode(self, ids):
        self.decode_calls += 1
        return self.processor.decode(ids)


def training_data(entries):
    """Original synthetic lexical surfaces, no publisher or external examples."""
    words = [word for word, _ in entries]
    if len(words) != 313 or len(set(words)) != 313 or len(reference.ROOTS) != 37:
        raise AssertionError("EXP019 source-neutral workload unexpectedly changed")
    return "".join(word + "\n" for _ in range(REPEATS) for word in words) + "".join(
        root + "\n" for root in reference.ROOTS
    )


def trainer_options(family, path, prefix):
    return {
        "input": str(path),
        "model_prefix": str(prefix),
        "model_type": family,
        "vocab_size": VOCAB_SIZE,
        "hard_vocab_limit": False,
        "character_coverage": 1.0,
        "byte_fallback": True,
        "normalization_rule_name": "identity",
        "add_dummy_prefix": False,
        "remove_extra_whitespaces": False,
        "input_sentence_size": 0,
        "shuffle_input_sentence": False,
        "num_threads": 2,
        "bos_id": -1,
        "eos_id": -1,
        "pad_id": -1,
    }


def train_model(family, text, directory):
    infile = directory / "train.txt"
    infile.write_text(text, encoding="utf-8")
    prefix = directory / ("sp_" + family)
    options = trainer_options(family, infile, prefix)
    spm.SentencePieceTrainer.train(**options)
    model = prefix.with_suffix(".model")
    data = model.read_bytes()
    processor = spm.SentencePieceProcessor(model_file=str(model))
    if not (259 <= processor.vocab_size() <= VOCAB_SIZE):
        raise AssertionError("actual SentencePiece vocabulary outside frozen cap")
    return processor, {
        "family": family,
        "requested_vocab": VOCAB_SIZE,
        "realized_vocab": processor.vocab_size(),
        "model_sha256": hashlib.sha256(data).hexdigest(),
        "training_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "trainer_options": {k: v for k, v in options.items()
                            if k not in ("input", "model_prefix")},
    }


def run_arm(selected, processor, *, reuse, collect=False):
    """Route only, without lexical rebuilding; collect exhaustive parity separately."""
    codec = CountingSentencePiece(processor)
    routes = [] if collect else None
    signature = hashlib.sha256()
    selection = Counter()
    outcomes = Counter()
    savings = 0
    exact_chosen = 0
    logical_encoder = logical_decoder = 0
    encode_hits = decode_hits = skipped = 0
    calls = 0
    for word, decisions in selected:
        session = RouteReuseSession(word, codec.encode, codec.decode) if reuse else None
        for decision in decisions:
            route = (session.route(decision) if session is not None
                     else route_decision(decision, codec.encode, codec.decode))
            calls += 1
            logical_encoder += route.encoder_calls
            logical_decoder += route.decoder_calls
            selection[route.source] += 1
            savings += route.saved_tokens
            for candidate in route.candidates:
                outcomes[candidate.outcome] += 1
            if collect:
                if processor.decode(list(route.ids)).encode("utf-8") != word.encode("utf-8"):
                    raise AssertionError("chosen stream is not UTF-8 exact")
                exact_chosen += 1
                routes.append(route)
                signature.update(json.dumps(
                    reference.route_signature(route), separators=(",", ":"),
                    ensure_ascii=False).encode("utf-8"))
                signature.update(b"\n")
        if session is not None:
            stats = session.stats
            encode_hits += stats.encoder_cache_hits
            decode_hits += stats.decoder_cache_hits
            skipped += stats.skipped_admissions
    return {
        "calls": {
            "encoder": codec.encode_calls, "decoder": codec.decode_calls,
            "encoder_cache_hits": encode_hits, "decoder_cache_hits": decode_hits,
            "skipped": skipped, "logical_encoder": logical_encoder,
            "logical_decoder": logical_decoder,
        },
        "route_calls": calls,
        "selected": dict(sorted(selection.items())),
        "candidate_outcomes": dict(sorted(outcomes.items())),
        "saved_tokens": savings,
        "chosen_exact": exact_chosen if collect else None,
        "signature_sha256": signature.hexdigest() if collect else None,
        "routes": routes,
    }


def scenario(entries, processor, name):
    depth_count = 4 if name == SCENARIOS[0] else 1
    selected = reference.selected_decisions(entries, depth_count)
    direct = run_arm(selected, processor, reuse=False, collect=True)
    reused = run_arm(selected, processor, reuse=True, collect=True)
    if direct["routes"] != reused["routes"]:
        raise AssertionError("full public route/decision/candidate parity failed")
    if direct["signature_sha256"] != reused["signature_sha256"]:
        raise AssertionError("route evidence hash mismatch")
    expected = len(entries) * depth_count
    if direct["route_calls"] != expected or reused["chosen_exact"] != expected:
        raise AssertionError("incomplete exact routes")
    for key in ("selected", "candidate_outcomes", "saved_tokens", "route_calls",
                "chosen_exact", "signature_sha256"):
        if direct[key] != reused[key]:
            raise AssertionError("public route output changed: " + key)
    if name == SCENARIOS[0]:
        if not (reused["calls"]["encoder"] < direct["calls"]["encoder"]
                and reused["calls"]["decoder"] < direct["calls"]["decoder"]):
            raise AssertionError("four-depth callback reuse was not observed")
    else:
        if not (reused["calls"]["encoder"] == direct["calls"]["encoder"]
                and reused["calls"]["decoder"] == direct["calls"]["decoder"]):
            raise AssertionError("cold session incorrectly claimed callback savings")
    preflight = {
        label: {k: v for k, v in arm.items() if k != "routes"}
        for label, arm in (("direct", direct), ("reuse", reused))
    }
    gc.collect()
    pairs = []
    for index in range(TRIALS):
        order = ["direct", "reuse"] if index % 2 == 0 else ["reuse", "direct"]
        timing = {}
        for label in order:
            started = time.perf_counter_ns()
            checked = run_arm(selected, processor, reuse=label == "reuse")
            timing[label] = time.perf_counter_ns() - started
            if checked["route_calls"] != expected or checked["saved_tokens"] != direct["saved_tokens"]:
                raise AssertionError("timed route workload changed")
        pairs.append({"pair": index, "order": order,
                      "direct_ns": timing["direct"], "reuse_ns": timing["reuse"]})
        gc.collect()
    left = statistics.median(pair["direct_ns"] for pair in pairs)
    right = statistics.median(pair["reuse_ns"] for pair in pairs)
    return {
        "name": name, "decisions_per_arm": expected,
        "preflight": preflight, "timings": pairs,
        "raw_timings_sha256": hashlib.sha256(json.dumps(
            pairs, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "median_direct_ns": left, "median_reuse_ns": right,
        "median_speedup": left / right,
        "improved": right < left,
        "passes_provisional_1_05x_gate": left / right > 1.05,
    }


def run():
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("two-CPU affinity support is mandatory for EXP021")
    allowed = sorted(os.sched_getaffinity(0))
    if len(allowed) < 2:
        raise RuntimeError("EXP021 requires two available CPU cores")
    cpus = allowed[:2]
    os.sched_setaffinity(0, cpus)
    if len(os.sched_getaffinity(0)) != 2:
        raise RuntimeError("failed to pin exactly two cores")
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("require PYTHONHASHSEED=0")
    entries = reference.make_decisions()
    text = training_data(entries)
    results = []
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp021-") as directory:
        folder = Path(directory)
        for family in FAMILIES:
            processor, model = train_model(family, text, folder)
            results.append({
                "model": model,
                "scenarios": [scenario(entries, processor, name) for name in SCENARIOS],
            })
    return {
        "schema_version": 1,
        "experiment": "EXP021",
        "environment": {
            "python": sys.version.split()[0],
            "sentencepiece": spm.__version__,
            "platform": platform.platform(),
            "hashseed": "0", "cpu_affinity": cpus, "timing_unit": "nanoseconds",
        },
        "workload": {
            "lexical_fixture": "EXP019 313 authored Swedish-inspired synthetic combinations",
            "root_count": len(reference.ROOTS), "word_count": len(entries),
            "depths": list(reference.DEPTHS), "training_repeats": REPEATS,
            "training_line_count": len(entries) * REPEATS + len(reference.ROOTS),
            "paired_rounds": TRIALS, "requested_vocab": VOCAB_SIZE,
            "models_trained_on_synthetic_words_only": True,
            "lexical_decisions_built_once_per_word": True,
        },
        "source_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "results": results,
        "limitations": [
            "Real SentencePiece C++ codec, but trained on authored synthetic words, not Swedish gold.",
            "Only compound-routing callback cost; does not measure vLLM throughput or causal LM loss.",
            "Negative and cold-use scenarios retained. Do not enable caches globally.",
        ],
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("never overwrite completed timing evidence")
    receipt = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, sort_keys=True, indent=2,
                                      ensure_ascii=False) + "\n", encoding="utf-8")
    for row in receipt["results"]:
        for case in row["scenarios"]:
            pre = case["preflight"]
            print(json.dumps({
                "family": row["model"]["family"], "case": case["name"],
                "speedup": case["median_speedup"],
                "median_direct_ms": case["median_direct_ns"] / 1e6,
                "median_reuse_ms": case["median_reuse_ns"] / 1e6,
                "calls_direct": pre["direct"]["calls"],
                "calls_reuse": pre["reuse"]["calls"],
                "selected": pre["direct"]["selected"],
                "candidate_outcomes": pre["direct"]["candidate_outcomes"],
            }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
