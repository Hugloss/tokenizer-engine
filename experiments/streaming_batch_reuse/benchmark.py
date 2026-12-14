"""EXP033: cold, equal-work, source-identical paired component benchmark.

Run from repository root with PYTHONHASHSEED=0 and PYTHONPATH=src.
Print one complete raw receipt JSON line for archiving without selecting runs.
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from tokenizer_engine.streaming_batch import prepare_streaming_batch
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_prepared import prepare_streaming_compound

BASELINE = "ee3421541eb4fda709b70e2ee1e0618e19171e8c"
ROUNDS = 7
ARMS = ("direct", "batch")
REPEATED = ("sparse_repeat", "dense_repeat", "unicode_repeat",
            "unknown_repeat")
SOURCES = ("src/tokenizer_engine/compounds.py",
           "src/tokenizer_engine/streaming_compounds.py",
           "src/tokenizer_engine/streaming_prepared.py",
           "src/tokenizer_engine/streaming_batch.py")


class CountedTokenizer(StreamingCompoundTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.callbacks = []

    def _edges(self, word, offset):
        self.callbacks.append((word, offset))
        return super()._edges(word, offset)


def workloads():
    left = ("skog", "snö", "berg", "hamn")
    right = ("väg", "hus", "dal", "hall")
    sparse = tuple(a + b for a in left for b in right)
    sparse_vocab = {**{a: 20+i for i, a in enumerate(left)},
                    **{b: 30+i for i, b in enumerate(right)}}
    unicode_left = ("🐎🐎", "räv", "åska", "snö")
    unicode_right = ("väg", "🌟🌟", "gång")
    unicode = tuple(a+b for a in unicode_left for b in unicode_right)
    unicode_vocab = {**{a: 15+i for i,a in enumerate(unicode_left)},
                     **{b: 17+i for i,b in enumerate(unicode_right)}}
    dense_vocab = {"a"*i: i+1 for i in range(2, 11)}
    dense_words = tuple("a"*i for i in (12,16,20))
    absent = tuple(f"okänt{i:02}🐎" for i in range(16))
    return (
        ("sparse_repeat", sparse_vocab, sparse*4, 6),
        ("dense_repeat", dense_vocab, dense_words*4, 6),
        ("unicode_repeat", unicode_vocab, unicode*4, 6),
        ("unknown_repeat", sparse_vocab, absent*4, 6),
        ("unique_control", sparse_vocab, sparse, 6),
    )


def cohort_sha():
    rows = workloads()
    data = [(name, sorted(vocab.items()), words, max_parts)
            for name,vocab,words,max_parts in rows]
    return sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def direct(tokenizer, words):
    prepared = tuple(prepare_streaming_compound(tokenizer, word)
                     for word in words)
    return tuple((p.snapshot, p.decision_top_k(3)) for p in prepared)


def batch(tokenizer, words):
    prepared = prepare_streaming_batch(tokenizer, iter(words))
    return tuple((prepared.at(i).snapshot, prepared.at(i).decision_top_k(3))
                 for i in range(len(words)))


def main():
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("Frozen experiment requires PYTHONHASHSEED=0")
    available = sorted(os.sched_getaffinity(0))
    if len(available) < 2:
        raise RuntimeError("Experiment requires two available CPU cores")
    cores = available[:2]
    os.sched_setaffinity(0, cores)
    if len(os.sched_getaffinity(0)) != 2:
        raise RuntimeError("Failed to bind exactly two cores")
    root = Path(__file__).resolve().parents[2]
    git_sha = subprocess.check_output(
        ["git","rev-parse","HEAD"], cwd=root, text=True).strip()
    source_hashes = {path:sha256((root/path).read_bytes()).hexdigest()
                     for path in SOURCES}
    receipt = {
        "study":"EXP033", "baseline_commit":BASELINE,
        "candidate_commit":git_sha, "python":sys.version.split()[0],
        "hash_seed":os.environ["PYTHONHASHSEED"],
        "affinity_cores":cores, "rounds":ROUNDS,
        "source_sha256":source_hashes, "selected_cohort_sha256":cohort_sha(),
        "scenarios":[],
    }
    for name,vocab,words,max_parts in workloads():
        tok = CountedTokenizer(vocab,max_parts=max_parts)
        tok.callbacks.clear()
        expected = direct(tok,words)
        direct_callbacks = tuple(tok.callbacks)
        tok.callbacks.clear()
        observed = batch(tok,words)
        batch_callbacks = tuple(tok.callbacks)
        if observed != expected:
            raise AssertionError(f"{name}: unequal full public snapshots/decisions")
        # A separate exact source-callback instrument, not inferred from code.
        direct_expected = sum(map(len,words))
        batch_expected = sum(map(len,set(words)))
        if (len(direct_callbacks)!=direct_expected
                or len(batch_callbacks)!=batch_expected):
            raise AssertionError(f"{name}: incorrect physical source callback count")
        samples=[]
        for round_id in range(ROUNDS):
            values={}
            for arm in (ARMS if round_id%2==0 else tuple(reversed(ARMS))):
                start=time.perf_counter_ns()
                result = direct(tok,words) if arm=="direct" else batch(tok,words)
                values[arm+"_ns"]=time.perf_counter_ns()-start
                if result != expected:
                    raise AssertionError(f"{name}: timed output mismatch")
            samples.append(values)
        direct_median=statistics.median(v["direct_ns"] for v in samples)
        batch_median=statistics.median(v["batch_ns"] for v in samples)
        receipt["scenarios"].append({
            "name":name, "occurrences":len(words),
            "unique_words":len(set(words)), "repetitions":len(words)//len(set(words)),
            "lexemes":len(vocab), "max_parts":max_parts,
            "direct_source_callbacks":len(direct_callbacks),
            "batch_source_callbacks":len(batch_callbacks),
            "full_snapshot_and_k3_equalities":len(words)*2,
            "timing_pairs_ns":samples, "direct_median_ns":direct_median,
            "batch_median_ns":batch_median,
            "cold_batch_speedup":direct_median/batch_median,
        })
    receipt["repeated_cohorts_pass_guard"]=all(
        row["cold_batch_speedup"]>=1.05 for row in receipt["scenarios"]
        if row["name"] in REPEATED
    )
    receipt["all_exact_comparisons"]=sum(
        row["full_snapshot_and_k3_equalities"] for row in receipt["scenarios"]
    )
    receipt["all_original_timing_samples"]=len(receipt["scenarios"])*ROUNDS*2
    print("EXP033_RECEIPT_BEGIN="+json.dumps(receipt,sort_keys=True))
    for row in receipt["scenarios"]:
        print(f'{row["name"]}: {row["cold_batch_speedup"]:.3f}x; '
              f'physical callbacks {row["direct_source_callbacks"]} -> '
              f'{row["batch_source_callbacks"]}')
    print(f'Frozen repeated-work guard: {receipt["repeated_cohorts_pass_guard"]}')
    return 0


if __name__=="__main__":
    sys.exit(main())
