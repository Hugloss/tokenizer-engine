"""Independent EXP022 full receipt, source-pin and exact-ranking replay.

Uses the frozen EXP018 fixture by path, not EXP022's benchmark/summarize
function. No timing is run here. The original source SHA256 and every raw
timing pair are protected by the recorded receipt byte hash.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.lexical_source import (
    compile_compound_lexical_source, rerank_lexical_source,
)
from tokenizer_engine.policy_lattice_rerank import (
    CompoundScorePolicy, rerank_compiled_lexical_lattice,
)
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE / "receipt_022.json"
RECEIPT_SHA256 = "139f85b2e1e026cec4e95479e8902a0c2a083dfaf998c08b88131693ffce0a61"
SOURCE_COMMIT = "c6bc7daab60e1b6cdec7c2796b66ad321930d32f"
SOURCE_SHA256 = {
    "experiments/policy_lattice_reuse/stable_benchmark_source.py": "f6c56ee01d9b07e3e21d5f10176fa0a61fe6215cdbff16c8450f3645f4ce6680",
    "experiments/source_only_lexical/benchmark.py": "b6d1cef085f7e223474bd71085cb0f537bb74ad4bda07e915da59a074777c778",
    "experiments/source_only_lexical/test_lexical_source_grid.py": "b5af53fa05d24b4d32bcccc42dbfc53f9664e6c9963aa26596a8e5d4b6ad3f1e",
    "experiments/stable_compound_rank/benchmark.py": "bcf2352da4c77e302a4186d8aeb2e47d1662f56f830287d5d2134d956756f6cf",
    "src/tokenizer_engine/compounds.py": "56b8bcd65fca058825880eb2861681752f351566771482ea8e0ba42c46585f66",
    "src/tokenizer_engine/lexical_source.py": "bec0ddc32f2e330bc702541f1880afe672117c784d086b94960c1336e327ecad",
    "src/tokenizer_engine/policy_lattice_rerank.py": "429b86c10fe7d78bed5ecc6b3c394890a1e19a6f9d3ce97a5196db40de3347bb",
    "src/tokenizer_engine/stable_compound_rank.py": "bc840689009c8ddfbb3eee7506abf53e7044dba770028f3f806cd1a3e83c6c24",
    "src/tokenizer_engine/utf8.py": "1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8",
    "tests/test_lexical_source.py": "81fe86f242acb953847e5c6c7668237f2f4987464f4229b172842661c5bbe35f"
}
ARMS = ("sparse_swedish_style", "medium_ab", "dense_ties")
EXPECTED_POLICIES = (
    CompoundScorePolicy(8, 2.0, 0.8, 0.5, 1.5, 0.0),
    CompoundScorePolicy(8, 1.5, 1.2, 0.6, 1.1, 0.0),
    CompoundScorePolicy(8, 3.0, 0.4, 1.0, 1.5, -1.0),
)


def require(ok, message):
    if not ok:
        raise ValueError("EXP022 audit: " + message)


def digest(value):
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()).hexdigest()


def read_receipt(path=ARCHIVE):
    raw = Path(path).read_bytes()
    require(len(raw) <= 100_000, "receipt oversize")
    require(hashlib.sha256(raw).hexdigest() == RECEIPT_SHA256,
            "original receipt SHA256 mismatch")
    return json.loads(raw)


def _source_fixture():
    path = HERE.parent / "policy_lattice_reuse" / "stable_benchmark_source.py"
    spec = importlib.util.spec_from_file_location("_exp022_audit_fixture", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("original EXP018 fixture unavailable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _model(vocab, policy):
    return CompoundTokenizer(
        vocab, max_parts=policy.max_parts, max_word_length=128,
        split_penalty=policy.split_penalty, linker_penalty=policy.linker_penalty,
        edit_penalty=policy.edit_penalty, whole_bonus=policy.whole_bonus,
        unknown_score=policy.unknown_score,
    )


def _rank_signature(ranking):
    return tuple(
        (item.score_units, item.analysis.status,
         tuple((p.start, p.end, p.byte_start, p.byte_end, p.lexeme, p.linker, p.edit)
               for p in item.analysis.pieces))
        for item in ranking.ranked
    )


def check_record(record, *, verify_files=True, verify_graphs=True,
                 verify_receipt_hash=True):
    """Raise for any changed original observation, source or arithmetic."""
    require(type(record) is dict, "record must be JSON object")
    if verify_receipt_hash:
        original = (json.dumps(record, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":"), allow_nan=False) + "\n").encode()
        require(hashlib.sha256(original).hexdigest() == RECEIPT_SHA256,
                "original raw observations changed")
    require(record["experiment"] == "022" and
            record["scope"] == "fictional_cold_component_only" and
            record["model_fits"] == 0, "experiment identity")
    require(record["source_commit"] == SOURCE_COMMIT and
            record["source_sha256"] == SOURCE_SHA256, "frozen source identity")
    require(record["seed"] == 18018 and record["rounds"] == 9 and
            record["words_per_arm"] == 64, "frozen experiment grid")
    require(record["hash_seed"] == "0" and record["cpu_affinity"] == [0, 1],
            "required two-core environment")
    require(record["policies"] == [vars(p) for p in EXPECTED_POLICIES],
            "changed frozen score policies")
    require(len(record["arms"]) == 3, "missing or duplicated experiment arm")
    if verify_files:
        for path, sha in SOURCE_SHA256.items():
            require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == sha,
                    "changed source: " + path)
    fixture = _source_fixture() if verify_graphs else None
    comparisons = 0
    for index, arm in enumerate(ARMS):
        row = record["arms"][index]
        require(row["arm"] == arm and row["words"] == 64,
                "missing/wrong arm: " + arm)
        require(len(row["paired_timings"]) == 9,
                "missing paired timings: " + arm)
        require(type(row["legacy_build_once_ns"]) is int and
                row["legacy_build_once_ns"] > 0 and
                type(row["source_only_build_once_ns"]) is int and
                row["source_only_build_once_ns"] > 0,
                "invalid first compilation cost: " + arm)
        for i, pair in enumerate(row["paired_timings"]):
            expected_order = ("legacy,source_only" if i % 2 == 0
                              else "source_only,legacy")
            require(pair["pair"] == i and pair["order"] == expected_order,
                    "invalid timing order: " + arm)
            require(all(type(pair[key]) is int and pair[key] > 0
                        for key in ("legacy_cold_ns", "source_only_cold_ns")),
                    "invalid timing observation: " + arm)
            require(pair["legacy_paths_checksum"] == row["source_ranked_paths"]
                    and pair["source_only_paths_checksum"] == row["source_ranked_paths"],
                    "incorrect timing work checksum: " + arm)
        baseline = statistics.median(
            pair["legacy_cold_ns"] for pair in row["paired_timings"])
        candidate = statistics.median(
            pair["source_only_cold_ns"] for pair in row["paired_timings"])
        require(row["summary"] == {
            "legacy_cold_median_ns": baseline,
            "source_only_cold_median_ns": candidate,
            "source_only_cold_speedup": baseline / candidate,
            "source_only_cold_regression": candidate > baseline,
        }, "incorrect timing arithmetic: " + arm)
        if verify_graphs:
            vocab, words = fixture.fixture(arm)
            require(len(words) == 64 and len(vocab) == row["lexemes"]
                    and digest(sorted(vocab.items())) == row["vocab_sha256"]
                    and digest(words) == row["words_sha256"],
                    "changed fictional source fixture: " + arm)
            models = tuple(_model(vocab, policy) for policy in EXPECTED_POLICIES)
            original = tuple(compile_stable_compound_rank(models[0], w)
                             for w in words)
            sources = tuple(compile_compound_lexical_source(models[0], w)
                            for w in words)
            require(all(a.source_edges == b.source_edges and
                        a.source_edge_count == b.source_edge_count and
                        a.byte_offsets == b.byte_offsets
                        for a, b in zip(original, sources)),
                    "lexical source mismatch: " + arm)
            require(row["source_edges"] ==
                    sum(src.source_edge_count for src in sources),
                    "changed source edge accounting: " + arm)
            results = []
            for policy, model in zip(EXPECTED_POLICIES, models):
                group = []
                for w, src, old in zip(words, sources, original):
                    new_rank = rerank_lexical_source(src, policy)
                    legacy = rerank_compiled_lexical_lattice(old, policy)
                    fresh = compile_stable_compound_rank(model, w)
                    require(new_rank == legacy == fresh and
                            all(x.analysis.verify_round_trip()
                                for x in new_rank.ranked),
                            "score, path or byte mismatch: " + arm)
                    group.append(new_rank)
                    comparisons += 1
                results.append(group)
            require(sum(len(r.ranked) for group in results for r in group)
                    == row["source_ranked_paths"],
                    "ranked path count mismatch: " + arm)
            require(digest([[_rank_signature(x) for x in group]
                            for group in results]) == row["ranked_sha256"],
                    "full ranking digest mismatch: " + arm)
    return {
        "experiment": "022",
        "status": "verified_synthetic_cold_source_component",
        "arms": len(ARMS),
        "raw_paired_timings": 27,
        "policy_word_comparisons": comparisons if verify_graphs else None,
    }


if __name__ == "__main__":
    print(json.dumps(check_record(read_receipt()), sort_keys=True))
