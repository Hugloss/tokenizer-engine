"""EXP064 long-running synthetic recombination stress sweep.

Checkpointed and resumable: each (lexicon size, seed) replicate appends one
JSON line to the receipt; rerunning skips completed replicates. Two worker
processes, matching the repository's two-core convention.

Usage:
  python -B experiments/compound_allomorphs/run_exp064.py \
      --receipt experiments/compound_allomorphs/receipt_064_v2.jsonl
  python -B experiments/compound_allomorphs/run_exp064.py --smoke
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from generator import generate          # noqa: E402
from harness import ARMS, make_tokenizer, paired_diff, score_arm  # noqa: E402

LEXICON_SIZES = (500, 2000, 8000)
SEEDS = tuple(range(1, 61))
# Penalty sensitivity: A5 only, middle lexicon size, first 10 seeds.
PENALTY_GRID = [(edit, split) for edit in (0.0, 0.25, 0.5, 1.0, 1.5)
                for split in (1.0, 2.0, 3.0)]


def run_replicate(task):
    n_stems, seed, sizes = task
    sizes = dict(sizes)
    version = sizes.get("version", 2)
    sizes.setdefault("n_train_compounds", max(4000, 2 * n_stems))
    lexicon, rows = generate(seed * 100003 + n_stems, n_stems, **sizes)
    arms, per_row = {}, {}
    for arm in ARMS:
        per_row[arm], arms[arm] = score_arm(make_tokenizer(lexicon, arm), rows)
    record = {"kind": "replicate", "version": version, "n_stems": n_stems, "seed": seed,
              "lexicon_entries": len(lexicon), "arms": arms,
              "paired_vs_a0": {arm: paired_diff(per_row["A0"], per_row[arm])
                               for arm in ARMS if arm != "A0"}}
    # Coverage ceiling: same arms with the unknown-score threshold removed,
    # separating "gold path not in lattice" from "gold path scored below
    # unknown_score" -- the dominant failure mode at count-only weights.
    record["coverage_ceiling"] = {}
    for arm in ("A0", "A5", "A7"):
        tokenizer = make_tokenizer(lexicon, arm,
                                   penalties={"unknown_score": -100.0})
        _, agg = score_arm(tokenizer, rows)
        record["coverage_ceiling"][arm] = {
            k: agg[k] for k in ("exact_boundary", "oracle_top8",
                                "unknown_rate", "simplex_false_split",
                                "derivation_split")}
    if n_stems == 2000 and seed <= 10:
        sensitivity = {}
        for edit, split in PENALTY_GRID:
            tokenizer = make_tokenizer(
                lexicon, "A5",
                penalties={"edit_penalty": edit, "split_penalty": split})
            _, agg = score_arm(tokenizer, rows)
            sensitivity[f"edit={edit},split={split}"] = {
                k: agg[k] for k in ("exact_boundary", "simplex_false_split",
                                    "derivation_split", "unknown_rate")}
        record["penalty_sensitivity_a5"] = sensitivity
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", default=os.path.join(
        os.path.dirname(__file__), "receipt_064_v2.jsonl"))
    parser.add_argument("--version", type=int, choices=(1, 2), default=2,
                        help="1 for historical replay, 2 for distinct cohorts")
    parser.add_argument("--smoke", action="store_true",
                        help="tiny single-process run, no receipt")
    parser.add_argument("--sizes", default=",".join(map(str, LEXICON_SIZES)),
                        help="comma-separated stem counts")
    parser.add_argument("--seed-start", type=int, default=SEEDS[0])
    parser.add_argument("--seed-end", type=int, default=SEEDS[-1])
    args = parser.parse_args()

    if args.smoke:
        record = run_replicate((500, 1, {"version": args.version, "n_train_compounds": 400,
                                         "n_test_compounds": 300,
                                         "n_simplex": 100,
                                         "n_derivations": 50}))
        for arm, agg in record["arms"].items():
            print(arm, "exact=%.3f" % agg["exact_boundary"],
                  "oracle=%.3f" % agg["oracle_top8"],
                  "false_split=%.3f" % agg["simplex_false_split"],
                  "unknown=%.3f" % agg["unknown_rate"])
        return

    done = set()
    if os.path.exists(args.receipt):
        with open(args.receipt) as handle:
            for line in handle:
                if line.strip():
                    rec = json.loads(line)
                    key = (rec["n_stems"], rec["seed"])
                    if rec.get("version", 1) != args.version or key in done:
                        raise ValueError("mixed versions or duplicate replicate")
                    done.add(key)
    sizes = sorted({int(x) for x in args.sizes.split(",")})
    seeds = range(args.seed_start, args.seed_end + 1)
    tasks = [(n, seed, {"version": args.version}) for n in sizes for seed in seeds
             if (n, seed) not in done]
    print(f"{len(done)} replicates already in receipt; "
          f"{len(tasks)} to run", flush=True)
    with open(args.receipt, "a") as handle, Pool(2) as pool:
        for i, record in enumerate(pool.imap_unordered(run_replicate, tasks),
                                   1):
            handle.write(json.dumps(record) + "\n")
            handle.flush()
            print(f"[{i}/{len(tasks)}] n_stems={record['n_stems']} "
                  f"seed={record['seed']} "
                  f"A0={record['arms']['A0']['exact_boundary']:.3f} "
                  f"A5={record['arms']['A5']['exact_boundary']:.3f} "
                  f"A7={record['arms']['A7']['exact_boundary']:.3f}",
                  flush=True)
    print("done")


if __name__ == "__main__":
    main()
