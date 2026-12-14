"""Independent EXP023 auditor: actual result parity, provenance and all timings.

No benchmark source import, no model fit, no network/codec dependency.
Checks arithmetic and raw evidence completeness, not language-model quality.
"""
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
    "src/tokenizer_engine/compiled_route_depths.py",
    "experiments/route_session/benchmark.py",
    "experiments/real_codec_routing/benchmark.py",
    "experiments/compiled_route_depths/benchmark.py",
)
FAMILIES = ("bpe", "unigram")
SCENARIOS = ("repeat_k1_3_8_16", "cold_k3")
TRIALS = 9


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return type(value) is str and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def pairs(items):
    result = {}
    for key, value in items:
        check(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def read_receipt(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=pairs)


def audit_receipt(raw, *, source_root=ROOT, check_sources=True):
    check(type(raw) is dict and raw.get("schema_version") == 1
          and raw.get("experiment") == "EXP023", "wrong experiment/schema")
    environment = raw.get("environment")
    check(type(environment) is dict, "environment missing")
    cpus = environment.get("cpu_affinity")
    check(type(cpus) is list and len(cpus) == 2
          and all(type(x) is int and x >= 0 for x in cpus)
          and cpus[0] != cpus[1] and environment.get("hashseed") == "0"
          and environment.get("timing_unit") == "nanoseconds"
          and environment.get("sentencepiece") == "0.2.1",
          "unqualified CPU/codec/seed environment")
    workload = raw.get("workload")
    check(type(workload) is dict
          and workload.get("word_count") == 313
          and workload.get("root_count") == 37
          and workload.get("depths") == [1, 3, 8, 16]
          and workload.get("paired_rounds") == 9
          and workload.get("model_training_outside_timing") is True
          and workload.get("lexical_analysis_outside_timing") is True
          and workload.get("real_swedish_gold") is False,
          "workload or source controls not frozen")
    hashes = raw.get("source_sha256")
    check(type(hashes) is dict and set(hashes) == set(SOURCES)
          and all(digest(v) for v in hashes.values()), "source identity missing")
    if check_sources:
        for path in SOURCES:
            check(hashlib.sha256((Path(source_root) / path).read_bytes()).hexdigest()
                  == hashes[path], "source SHA256 mismatch: " + path)
    results = raw.get("results")
    check(type(results) is list and len(results) == 2, "both codecs required")
    output = {}
    training_sha = None
    for family, family_row in zip(FAMILIES, results):
        check(type(family_row) is dict and type(family_row.get("model")) is dict,
              "missing model")
        model = family_row["model"]
        check(model.get("family") == family and model.get("requested_vocab") == 512
              and type(model.get("realized_vocab")) is int
              and 259 <= model["realized_vocab"] <= 512
              and digest(model.get("model_sha256"))
              and digest(model.get("canonical_model_sha256"))
              and digest(model.get("training_sha256")), "model identity/size")
        training_sha = model["training_sha256"] if training_sha is None else training_sha
        check(model["training_sha256"] == training_sha,
              "model families used different training bytes")
        opts = model.get("trainer_options")
        check(type(opts) is dict and opts.get("model_type") == family
              and opts.get("vocab_size") == 512
              and opts.get("byte_fallback") is True
              and opts.get("normalization_rule_name") == "identity"
              and opts.get("add_dummy_prefix") is False
              and opts.get("remove_extra_whitespaces") is False
              and opts.get("hard_vocab_limit") is False
              and opts.get("num_threads") == 2,
              "trainer controls changed")
        cases = family_row.get("scenarios")
        check(type(cases) is list and len(cases) == 2,
              "must preserve cold and repeated conditions")
        for idx, (name, cell) in enumerate(zip(SCENARIOS, cases)):
            check(type(cell) is dict and cell.get("name") == name,
                  "scenario identity changed")
            expected = 1252 if idx == 0 else 313
            arms = ("direct", "session", "compiled") if idx == 0 else ("direct", "compiled")
            check(cell.get("decisions_per_arm") == expected
                  and cell.get("arms") == list(arms),
                  "wrong decisions or arms")
            pre = cell.get("preflight")
            check(type(pre) is dict and set(pre) == set(arms),
                  "missing exact output preflight")
            first = pre["direct"]
            for arm, result in pre.items():
                check(type(result) is dict and result.get("arm") == arm
                      and result.get("route_calls") == expected
                      and result.get("exact_routes") == expected
                      and digest(result.get("route_signature_sha256"))
                      and all(type(result.get(key)) is int and result[key] >= 0
                              for key in ("physical_encoder", "physical_decoder",
                                          "logical_encoder", "logical_decoder",
                                          "tokens_saved")),
                      "invalid public/physical route evidence")
                counts = result.get("selected")
                outcomes = result.get("candidate_outcomes")
                check(type(counts) is dict and set(counts) <= {"whole", "compound"}
                      and sum(counts.values()) == expected
                      and all(type(x) is int and x >= 0 for x in counts.values()),
                      "selected route count mismatch")
                check(type(outcomes) is dict
                      and outcomes.get("whole") == expected
                      and all(type(x) is int and x >= 0 for x in outcomes.values()),
                      "candidate outcomes incomplete")
                check(result["physical_encoder"] <= result["logical_encoder"]
                      and result["physical_decoder"] <= result["logical_decoder"],
                      "physical calls exceed logical work")
                for key in ("route_calls", "exact_routes",
                            "route_signature_sha256", "logical_encoder",
                            "logical_decoder", "tokens_saved", "selected",
                            "candidate_outcomes"):
                    check(result[key] == first[key],
                          "public output changed: " + key)
                check(result["physical_encoder"] <= first["physical_encoder"]
                      and result["physical_decoder"] <= first["physical_decoder"],
                      "cached arm performs extra codec calls")
            if idx == 0:
                check(pre["compiled"]["physical_encoder"] < first["physical_encoder"]
                      and pre["session"]["physical_encoder"] < first["physical_encoder"]
                      and pre["compiled"]["physical_decoder"] < first["physical_decoder"],
                      "compiled repeated routing failed to reuse callbacks")
            else:
                check(pre["compiled"]["physical_encoder"] == first["physical_encoder"]
                      and pre["compiled"]["physical_decoder"] == first["physical_decoder"],
                      "cold route incorrectly claims saved callbacks")
            observations = cell.get("timings")
            check(type(observations) is list and len(observations) == TRIALS,
                  "missing raw timing observation")
            for j, pair in enumerate(observations):
                order = list(arms[j % len(arms):] + arms[:j % len(arms)])
                check(type(pair) is dict
                      and set(pair) == {"pair", "order", *(x + "_ns" for x in arms)}
                      and type(pair["pair"]) is int and pair["pair"] == j
                      and pair["order"] == order
                      and all(type(pair[a + "_ns"]) is int and pair[a + "_ns"] > 0
                              for a in arms), "missing/corrupt arm timing or order")
            actual = hashlib.sha256(json.dumps(observations,
                                    sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            check(cell.get("timings_sha256") == actual,
                  "original raw timing pair changed")
            medians = {arm + "_ns": statistics.median(
                pair[arm + "_ns"] for pair in observations) for arm in arms}
            check(cell.get("median_ns") == medians, "median arithmetic changed")
            ratio = medians["direct_ns"] / medians["compiled_ns"]
            observed = cell.get("direct_over_compiled")
            check(type(observed) in (float, int) and math.isfinite(observed)
                  and math.isclose(ratio, observed, rel_tol=1e-12)
                  and cell.get("passes_1_05x_compiled_gate") is (ratio > 1.05),
                  "fabricated speedup/outcome")
            if "session" in arms:
                session = medians["direct_ns"] / medians["session_ns"]
                check(type(cell.get("direct_over_session")) in (float, int)
                      and math.isclose(cell["direct_over_session"],
                                       session, rel_tol=1e-12),
                      "session speedup altered")
            else:
                check(cell.get("direct_over_session") is None,
                      "cold session scenario invented")
            output[family + ":" + name] = {
                "direct_ms": medians["direct_ns"] / 1e6,
                "compiled_ms": medians["compiled_ns"] / 1e6,
                "session_ms": (medians["session_ns"] / 1e6 if "session" in arms else None),
                "compiled_speedup": ratio,
                "selected": first["selected"],
                "tokens_saved": first["tokens_saved"],
                "exact_routes": expected,
                "passes_gate": ratio > 1.05,
            }
    return output


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(audit_receipt(read_receipt(args.receipt), source_root=args.root),
                     sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
