"""Independent EXP021 auditor: complete real-codec receipts, not quality scores."""
from argparse import ArgumentParser
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[2]
SOURCES = (
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/route_session.py",
    "experiments/route_session/benchmark.py",
    "experiments/real_codec_routing/benchmark.py",
)
FAMILIES = ("bpe", "unigram")
SCENARIOS = ("repeat_k1_3_8_16", "cold_k3")
CALL_FIELDS = {
    "encoder", "decoder", "encoder_cache_hits", "decoder_cache_hits",
    "skipped", "logical_encoder", "logical_decoder",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(value):
    return type(value) is str and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def unique_pairs(items):
    output = {}
    for key, value in items:
        require(key not in output, "duplicate JSON key: " + key)
        output[key] = value
    return output


def read_receipt(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=unique_pairs)


def audit_receipt(raw, *, source_root=ROOT, check_sources=True):
    require(type(raw) is dict and raw.get("schema_version") == 1
            and raw.get("experiment") == "EXP021", "wrong experiment/schema")
    environment = raw.get("environment")
    require(type(environment) is dict, "environment missing")
    cpus = environment.get("cpu_affinity")
    require(type(cpus) is list and len(cpus) == 2
            and all(type(n) is int and n >= 0 for n in cpus)
            and cpus[0] != cpus[1], "two independent affinity cores required")
    require(environment.get("hashseed") == "0"
            and environment.get("timing_unit") == "nanoseconds"
            and type(environment.get("sentencepiece")) is str
            and environment["sentencepiece"], "codec/version/seed/timing control missing")
    meta = raw.get("workload")
    require(type(meta) is dict and meta.get("root_count") == 37
            and meta.get("word_count") == 313
            and meta.get("depths") == [1, 3, 8, 16]
            and meta.get("training_repeats") == 16
            and meta.get("training_line_count") == 5045
            and meta.get("paired_rounds") == 9
            and meta.get("requested_vocab") == 512
            and meta.get("models_trained_on_synthetic_words_only") is True
            and meta.get("lexical_decisions_built_once_per_word") is True,
            "EXP021 workload or training source changed")
    hashes = raw.get("source_sha256")
    require(type(hashes) is dict and set(hashes) == set(SOURCES)
            and all(sha256(value) for value in hashes.values()),
            "incomplete code/fixture provenance")
    if check_sources:
        for path in SOURCES:
            require(hashlib.sha256((Path(source_root) / path).read_bytes()).hexdigest()
                    == hashes[path], "source hash mismatch: " + path)
    families = raw.get("results")
    require(type(families) is list and len(families) == 2,
            "must preserve both model families")
    audit = {}
    source_training_hash = None
    for family, family_row in zip(FAMILIES, families):
        require(type(family_row) is dict, "missing family")
        model = family_row.get("model")
        require(type(model) is dict and model.get("family") == family
                and model.get("requested_vocab") == 512
                and type(model.get("realized_vocab")) is int
                and 259 <= model["realized_vocab"] <= 512
                and sha256(model.get("model_sha256"))
                and sha256(model.get("training_sha256")), "model identity/cap mismatch")
        if source_training_hash is None:
            source_training_hash = model["training_sha256"]
        require(model["training_sha256"] == source_training_hash,
                "families received different training data")
        conf = model.get("trainer_options")
        require(type(conf) is dict and conf.get("model_type") == family
                and conf.get("vocab_size") == 512
                and conf.get("byte_fallback") is True
                and conf.get("normalization_rule_name") == "identity"
                and conf.get("add_dummy_prefix") is False
                and conf.get("remove_extra_whitespaces") is False
                and conf.get("hard_vocab_limit") is False
                and conf.get("num_threads") == 2, "trainer pre-registration mismatch")
        scenarios = family_row.get("scenarios")
        require(type(scenarios) is list and len(scenarios) == 2,
                "missing cold or repeated scenario")
        for idx, (name, row) in enumerate(zip(SCENARIOS, scenarios)):
            expected = 1252 if idx == 0 else 313
            require(type(row) is dict and row.get("name") == name
                    and row.get("decisions_per_arm") == expected,
                    "scenario or decision count differs")
            pre = row.get("preflight")
            require(type(pre) is dict and set(pre) == {"direct", "reuse"},
                    "missing exact preflight")
            direct, reuse = pre["direct"], pre["reuse"]
            for label, item in (("direct", direct), ("reuse", reuse)):
                require(type(item) is dict and item.get("route_calls") == expected
                        and item.get("chosen_exact") == expected
                        and sha256(item.get("signature_sha256"))
                        and type(item.get("saved_tokens")) is int
                        and item["saved_tokens"] >= 0, label + ": no verified route parity")
                selected, outcomes, calls = (
                    item.get("selected"), item.get("candidate_outcomes"), item.get("calls"))
                require(type(selected) is dict and set(selected) <= {"whole", "compound"}
                        and all(type(n) is int and n >= 0 for n in selected.values())
                        and sum(selected.values()) == expected,
                        label + ": selected-route counts inconsistent")
                require(type(outcomes) is dict and "whole" in outcomes
                        and outcomes["whole"] == expected
                        and all(type(v) is int and v >= 0 for v in outcomes.values()),
                        label + ": candidate outcomes missing")
                require(type(calls) is dict and set(calls) == CALL_FIELDS
                        and all(type(v) is int and v >= 0 for v in calls.values()),
                        label + ": callback accounting missing")
                require(calls["encoder"] + calls["encoder_cache_hits"]
                        == calls["logical_encoder"]
                        and calls["decoder"] + calls["decoder_cache_hits"]
                        == calls["logical_decoder"], label + ": inconsistent reuse accounting")
                if label == "direct":
                    require(calls["encoder_cache_hits"] == 0
                            and calls["decoder_cache_hits"] == 0
                            and calls["skipped"] == 0,
                            "baseline is not uncached")
            for key in ("route_calls", "chosen_exact", "signature_sha256",
                        "selected", "candidate_outcomes", "saved_tokens"):
                require(direct[key] == reuse[key], "direct/reuse differed: " + key)
            a, b = direct["calls"], reuse["calls"]
            require(a["logical_encoder"] == b["logical_encoder"]
                    and a["logical_decoder"] == b["logical_decoder"],
                    "logical routing changed")
            if idx == 0:
                require(b["encoder"] < a["encoder"] and b["decoder"] < a["decoder"]
                        and b["encoder_cache_hits"] > 0 and b["decoder_cache_hits"] > 0,
                        "four-depth reuse did not reduce callback work")
            else:
                require(b["encoder"] == a["encoder"]
                        and b["decoder"] == a["decoder"]
                        and b["encoder_cache_hits"] == 0
                        and b["decoder_cache_hits"] == 0,
                        "cold one-shot arm claimed callback reuse")
            pairs = row.get("timings")
            require(type(pairs) is list and len(pairs) == 9,
                    "all nine timing pairs required")
            for j, pair in enumerate(pairs):
                require(type(pair) is dict and set(pair) ==
                        {"pair", "order", "direct_ns", "reuse_ns"}
                        and type(pair["pair"]) is int and pair["pair"] == j
                        and pair["order"] ==
                        (["direct", "reuse"] if j % 2 == 0 else ["reuse", "direct"])
                        and type(pair["direct_ns"]) is int and pair["direct_ns"] > 0
                        and type(pair["reuse_ns"]) is int and pair["reuse_ns"] > 0,
                        "missing/invalid paired observation")
            digest = hashlib.sha256(json.dumps(
                pairs, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
            require(row.get("raw_timings_sha256") == digest, "raw timings digest mismatch")
            left = statistics.median(p["direct_ns"] for p in pairs)
            right = statistics.median(p["reuse_ns"] for p in pairs)
            ratio = left / right
            require(row.get("median_direct_ns") == left
                    and row.get("median_reuse_ns") == right
                    and type(row.get("median_speedup")) in (float, int)
                    and math.isfinite(row["median_speedup"])
                    and math.isclose(row["median_speedup"], ratio, rel_tol=1e-12)
                    and row.get("improved") is (right < left)
                    and row.get("passes_provisional_1_05x_gate") is (ratio > 1.05),
                    "timing arithmetic or outcome label mismatch")
            audit[family + ":" + name] = {
                "direct_median_ms": left / 1e6,
                "reuse_median_ms": right / 1e6,
                "speedup": ratio,
                "callback_encoder_direct": a["encoder"],
                "callback_encoder_reuse": b["encoder"],
                "callback_decoder_direct": a["decoder"],
                "callback_decoder_reuse": b["decoder"],
                "exact_routes": expected,
                "provisional_1_05x_gate": ratio > 1.05,
            }
    return audit


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(audit_receipt(read_receipt(args.receipt),
                                   source_root=args.root), sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
