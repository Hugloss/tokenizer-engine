"""EXP065: unknown-span partial analysis on EXP064 synthetic replicates.

Question: on compounds with a withheld constituent (EXP064's
unknown-constituent stratum, exact ~5-7% for every arm), how much exact
boundary recovery does one unknown span buy, and at what false-partial cost
on simplex/derivation negatives and known compounds? Synthetic shapes only;
no Swedish claim. Separate scoring from harness.py so the running EXP064
sweep's code is untouched.
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from generator import generate                       # noqa: E402
from harness import ARMS                             # noqa: E402
from tokenizer_engine.compounds import CompoundTokenizer  # noqa: E402

PENALTIES = [(0.0, 0.05), (0.5, 0.05), (1.0, 0.1), (2.0, 0.2)]


def evaluate(n_stems, seeds):
    rows_out = []
    for seed in seeds:
        lexicon, rows = generate(seed * 100003 + n_stems, n_stems,
                                 n_train_compounds=max(4000, 2 * n_stems), version=1)
        for penalty, per_char in PENALTIES:
            tokenizer = CompoundTokenizer(
                lexicon, max_parts=8, **ARMS["A7"],
                allow_unknown_span=True, unknown_span_penalty=penalty,
                unknown_span_per_char=per_char)
            stats = {"unknown_exact": [], "known_exact": [],
                     "simplex_partial": [], "derivation_partial": []}
            for row in rows:
                top = tokenizer.analyze(row["surface"])[0]
                exact = top.boundaries == tuple(row["boundaries"]) \
                    and top.status in ("recognized", "partial")
                if row["cohort"] == "compound":
                    key = ("unknown_exact" if "unknown_constituent"
                           in row["stratum"] else "known_exact")
                    stats[key].append(exact)
                elif row["cohort"] == "simplex":
                    stats["simplex_partial"].append(top.status == "partial")
                else:
                    stats["derivation_partial"].append(
                        top.status == "partial")
            rows_out.append((penalty, per_char,
                             {k: statistics.mean(v) for k, v in stats.items()}))
    print(f"## {n_stems} stems, seeds {seeds[0]}-{seeds[-1]}")
    print("| penalty,per_char | unknown-constituent exact | known exact | "
          "simplex partial | derivation partial |")
    print("|---|---|---|---|---|")
    for penalty, per_char in PENALTIES:
        subset = [r[2] for r in rows_out
                  if r[0] == penalty and r[1] == per_char]
        def col(key):
            values = [s[key] for s in subset]
            return f"{statistics.mean(values):.3f}±{statistics.stdev(values):.3f}"
        print(f"| {penalty},{per_char} | {col('unknown_exact')} | "
              f"{col('known_exact')} | {col('simplex_partial')} | "
              f"{col('derivation_partial')} |")


if __name__ == "__main__":
    print("# EXP065 v2 • recognized paths first, generator v1")
    evaluate(500, list(range(1, 11)))
    evaluate(2000, list(range(1, 11)))
