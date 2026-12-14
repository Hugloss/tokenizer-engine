"""Independent source-neutral EXP024 receipt verifier (no SentencePiece imports).

Checks observed synthetic per-word exactness, fixtures, token conservation,
all six model arms, cold/repeated timing pairs and original source SHA-256s.
This does not certify language-model quality or reproduce trained model weights.
"""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[2]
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
GRID = (
    ("bpe", 384, "raw"), ("bpe", 384, "hybrid"),
    ("bpe", 512, "raw"), ("bpe", 512, "hybrid"),
    ("unigram", 512, "raw"), ("unigram", 512, "hybrid"),
)
SPLITS = {"validation": 98, "test": 93}
DEPTHS = [1, 3, 8, 16]
OUTCOMES = {"whole", "dominated", "accepted", "decode_error", "decode_mismatch"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def good_digest(text):
    return type(text) is str and bool(re.fullmatch(r"[a-f0-9]{64}", text))


def strict_pairs(items):
    output = {}
    for key, value in items:
        require(key not in output, "duplicate JSON key: " + key)
        output[key] = value
    return output


def read_receipt(path):
    target = Path(path)
    contents = target.read_bytes()
    if target.suffix == ".xz":
        contents = lzma.decompress(contents)
    return json.loads(contents.decode("utf-8"), object_pairs_hook=strict_pairs)


def aggregate(rows):
    by_group = {}
    for group in sorted({r["group"] for r in rows}):
        rr = [r for r in rows if r["group"] == group]
        by_group[group] = {
            "n": len(rr),
            "whole": sum(r["whole"] for r in rr),
            "exp012_adaptive": sum(r["exp012_adaptive"] for r in rr),
            "route_k1": sum(r["route_k1"] for r in rr),
            "route_k3": sum(r["route_k3"] for r in rr),
            "route_k16": sum(r["route_k16"] for r in rr),
            "selected_compound": sum(r["selected_k16"] == "compound" for r in rr),
        }
    outcomes = Counter()
    for r in rows:
        outcomes.update(r["candidate_outcomes"])
    return {
        "n": len(rows),
        "whole_tokens": sum(r["whole"] for r in rows),
        "exp012_adaptive_tokens": sum(r["exp012_adaptive"] for r in rows),
        "route_k1_tokens": sum(r["route_k1"] for r in rows),
        "route_k3_tokens": sum(r["route_k3"] for r in rows),
        "route_k16_tokens": sum(r["route_k16"] for r in rows),
        "route_k1_compounds": sum(r["selected_k1"] == "compound" for r in rows),
        "route_k16_compounds": sum(r["selected_k16"] == "compound" for r in rows),
        "exp012_component_routes": sum(r["exp012_source"] == "components" for r in rows),
        "exact_compiled_pairs": 4 * len(rows),
        "unknown_whole_tokens": sum(r["unknown_whole_ids"] for r in rows),
        "unknown_route_tokens": sum(r["unknown_route_ids"] for r in rows),
        "candidate_outcomes": dict(sorted(outcomes.items())),
        "by_group": by_group,
    }


def audit_receipt(raw, *, source_root=ROOT, check_sources=True):
    require(type(raw) is dict and raw.get("schema_version") == 1
            and raw.get("experiment") == "EXP024", "wrong experiment/schema")
    environment = raw.get("environment")
    require(type(environment) is dict, "environment missing")
    cpus = environment.get("cpu_affinity")
    require(type(cpus) is list and len(cpus) == 2 and cpus[0] != cpus[1]
            and all(type(v) is int and v >= 0 for v in cpus)
            and environment.get("hashseed") == "0"
            and environment.get("timing_unit") == "nanoseconds"
            and environment.get("sentencepiece") == "0.2.1",
            "unqualified CPU/codec/seed")
    w = raw.get("workload")
    require(type(w) is dict and w.get("lexicon_size") == 37
            and [w.get(x) for x in ("train", "validation", "test")] == [122, 98, 93]
            and w.get("model_grid") == [list(g) for g in GRID]
            and w.get("depths") == DEPTHS
            and w.get("paired_rounds") == 9
            and w.get("real_swedish_gold") is False,
            "EXP024 frozen workload changed")
    hashes = raw.get("source_sha256")
    require(type(hashes) is dict and set(hashes) == set(SOURCES)
            and all(good_digest(v) for v in hashes.values()),
            "missing source provenance")
    if check_sources:
        for path in SOURCES:
            require(hashlib.sha256((Path(source_root) / path).read_bytes()).hexdigest()
                    == hashes[path], "source SHA mismatch: " + path)
    results = raw.get("models")
    require(type(results) is list and len(results) == 6, "six complete model fits required")
    text_hash = {}
    observed_ids_by_split = {}
    audit = {}
    for (family, cap, policy), item in zip(GRID, results):
        require(type(item) is dict and type(item.get("model")) is dict, "model entry missing")
        model = item["model"]
        require((model.get("family"), model.get("requested_cap"), model.get("policy"))
                == (family, cap, policy)
                and type(model.get("realized_vocab")) is int
                and 259 <= model["realized_vocab"] <= cap
                and all(good_digest(model.get(k)) for k in (
                    "model_sha256", "canonical_model_sha256", "training_sha256")),
                "model grid, cap or identity invalid")
        exposure = model.get("exposure")
        require(type(exposure) is dict
                and exposure.get("original_utf8_bytes") == 11366,
                "original training-byte exposure changed")
        if policy in text_hash:
            require(text_hash[policy] == model["training_sha256"],
                    "training text changed within policy")
        else:
            text_hash[policy] = model["training_sha256"]
        opts = model.get("trainer_options")
        require(type(opts) is dict and opts.get("model_type") == family
                and opts.get("vocab_size") == cap
                and opts.get("byte_fallback") is True
                and opts.get("normalization_rule_name") == "identity"
                and opts.get("add_dummy_prefix") is False
                and opts.get("remove_extra_whitespaces") is False
                and opts.get("split_by_whitespace") is False
                and opts.get("num_threads") == 2, "model fit changed from EXP012 recipe")
        entries = item.get("per_word")
        require(type(entries) is list and len(entries) == 191, "all original observations required")
        records = {split: [] for split in SPLITS}
        per_source = set()
        for row in entries:
            require(type(row) is dict, "malformed per-word evidence")
            name = row.get("split")
            group, word, identity = row.get("group"), row.get("word"), row.get("source_id")
            require(name in SPLITS and type(word) is str and word
                    and type(group) is str and type(identity) is str
                    and identity == f"EXP008|{group}|{word}"
                    and identity not in per_source,
                    "source identity duplicate/missing")
            per_source.add(identity)
            fold = hashlib.sha256(identity.encode("utf-8")).digest()[0] % 3
            expected_split = ("train", "validation", "test")[fold]
            require(name == expected_split, "held-out row split leakage")
            require(row.get("n_bytes") == len(word.encode("utf-8"))
                    and row.get("known_simplex") is (group == "known_simplex"),
                    "UTF-8 length or group changed")
            for key in ("whole", "exp012_adaptive", "route_k1", "route_k3",
                        "route_k16", "saved_k1", "saved_k16",
                        "plan_physical_encoder", "plan_physical_decoder",
                        "unknown_whole_ids", "unknown_route_ids"):
                require(type(row.get(key)) is int and row[key] >= 0,
                        "missing/invalid route count: " + key)
            require(row["whole"] > 0
                    and row["exp012_adaptive"] > 0
                    and 0 < row["route_k16"] <= row["route_k3"] <= row["route_k1"] <= row["whole"]
                    and row["exp012_adaptive"] <= row["whole"]
                    and row["saved_k1"] == row["whole"] - row["route_k1"]
                    and row["saved_k16"] == row["whole"] - row["route_k16"],
                    "token monotonicity/conservation failed")
            require(row.get("selected_k1") in ("whole", "compound")
                    and row.get("selected_k16") in ("whole", "compound")
                    and row.get("exp012_source") in ("whole", "components"),
                    "invalid chosen route")
            require((row["selected_k1"] == "compound") == (row["saved_k1"] > 0)
                    and (row["selected_k16"] == "compound") == (row["saved_k16"] > 0),
                    "selected route token count inconsistent")
            require(type(row.get("source_whole_protected")) is bool
                    and not (group == "known_simplex" and not row["source_whole_protected"])
                    and not (row["source_whole_protected"] and row["selected_k16"] != "whole"),
                    "known complete-word protection violated")
            outcomes = row.get("candidate_outcomes")
            require(type(outcomes) is dict and set(outcomes) <= OUTCOMES
                    and outcomes.get("whole") == 1
                    and all(type(count) is int and count >= 0 for count in outcomes.values()),
                    "candidate outcomes incomplete")
            for flag in ("whole_exact", "adaptive_exact", "all_direct_compiled_equal",
                         "all_route_decodes_exact"):
                require(row.get(flag) is True, "bad byte-exact/direct parity: " + flag)
            records[name].append(row)
        splits = item.get("splits")
        require(type(splits) is dict and set(splits) == set(SPLITS),
                "split summaries missing")
        for split, expected in SPLITS.items():
            rr = records[split]
            require(len(rr) == expected
                    and type(splits[split]) is dict
                    and splits[split].get("n") == expected
                    and good_digest(splits[split].get("route_signature_sha256"))
                    and splits[split].get("stats") == aggregate(rr),
                    "grouped results/counts differ from original observations")
            identities = tuple(sorted(r["source_id"] for r in rr))
            if split in observed_ids_by_split:
                require(observed_ids_by_split[split] == identities,
                        "different held-out word identities across model arms")
            else:
                observed_ids_by_split[split] = identities
        timings = item.get("timings")
        require(type(timings) is list and len(timings) == 2,
                "cold/repeat latency controls absent")
        for idx, mode in enumerate(("cold", "repeat")):
            cell = timings[idx]
            arms = ["codec_only", "one_shot"] if mode == "cold" else [
                "multi_direct", "multi_compiled"]
            require(type(cell) is dict and cell.get("name") == mode
                    and cell.get("arms") == arms,
                    "latency arm identity differs")
            pairs = cell.get("observations")
            require(type(pairs) is list and len(pairs) == 9,
                    "all nine timing pairs required")
            seen_left = seen_right = None
            for j, pair in enumerate(pairs):
                require(type(pair) is dict and set(pair) == {
                    "pair", "order", "left_ns", "right_ns",
                    "left_tokens_or_savings", "right_tokens_or_savings",
                } and pair.get("pair") == j
                and pair.get("order") == (arms if j % 2 == 0 else list(reversed(arms)))
                and all(type(pair.get(key)) is int and pair[key] >= (1 if key.endswith("_ns") else 0)
                        for key in ("left_ns", "right_ns",
                                    "left_tokens_or_savings", "right_tokens_or_savings")),
                        "corrupt timing observation/order")
                left_total = pair["left_tokens_or_savings"]
                right_total = pair["right_tokens_or_savings"]
                seen_left = left_total if seen_left is None else seen_left
                seen_right = right_total if seen_right is None else seen_right
                require(left_total == seen_left and right_total == seen_right,
                        "timed token/savings counts changed across pairs")
                if mode == "repeat":
                    require(left_total == right_total
                            and left_total >= 0,
                            "public compiled route choice differs in timed arm")
            if mode == "cold":
                require(seen_left == splits["test"]["stats"]["whole_tokens"]
                        and seen_right == splits["test"]["stats"]["route_k3_tokens"],
                        "cold routing/codec token counts not reproducible")
            else:
                # k1/k3/k8/k16: no k8 saved sum recorded; compare direct and
                # compiled totals, full parity was preflight checked.
                require(seen_left == seen_right, "repeated whole route mismatch")
            actual = hashlib.sha256(json.dumps(
                pairs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            require(cell.get("observations_sha256") == actual,
                    "original raw timing pair changed")
            left = statistics.median(x["left_ns"] for x in pairs)
            right = statistics.median(x["right_ns"] for x in pairs)
            ratio = left / right
            require(cell.get("median_left_ns") == left
                    and cell.get("median_right_ns") == right
                    and type(cell.get("median_speedup_left_over_right")) in (float, int)
                    and math.isfinite(cell["median_speedup_left_over_right"])
                    and math.isclose(cell["median_speedup_left_over_right"], ratio, rel_tol=1e-12)
                    and cell.get("ratio_greater_than_one") is (left > right),
                    "fabricated latency/median outcome")
        key = f"{family}:{cap}:{policy}"
        audit[key] = {
            "realized_vocab": model["realized_vocab"],
            "test": splits["test"]["stats"],
            "cold_codec_over_routing": timings[0]["median_speedup_left_over_right"],
            "multi_direct_over_compiled": timings[1]["median_speedup_left_over_right"],
        }
    # The historic BPE512 pair is a known source identity check, not an
    # independently discovered outcome. Never tune on these 93 test forms.
    require(audit["bpe:512:raw"]["test"]["whole_tokens"] == 198
            and audit["bpe:512:hybrid"]["test"]["exp012_adaptive_tokens"] == 191,
            "EXP012 BPE512 historical token counts not reproduced")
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
