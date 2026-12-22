"""EXP066: structural abstention cost/benefit on EXP064 synthetic replicates.

decide() with and without structural_abstention (A7 flags): abstention rate
by cohort, and exactness of the safe output. Synthetic shapes
only. The question is how much extra abstention the structural check buys
and where it lands.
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


def evaluate(n_stems, seeds):
    per_flag = {False: [], True: []}
    for seed in seeds:
        lexicon, rows = generate(seed * 100003 + n_stems, n_stems,
                                 n_train_compounds=max(4000, 2 * n_stems), version=1)
        for flag in (False, True):
            tokenizer = CompoundTokenizer(
                lexicon, max_parts=8, **ARMS["A7"],
                structural_abstention=flag)
            stats = {}
            for cohort in ("compound", "simplex", "derivation"):
                subset = [r for r in rows if r["cohort"] == cohort]
                decisions = [tokenizer.decide(r["surface"]) for r in subset]
                stats[cohort] = {
                    "abstain": statistics.mean(d.abstained
                                               for d in decisions),
                    "safe_exact": statistics.mean(
                        d.safe.boundaries == tuple(r["boundaries"])
                        and d.safe.status == "recognized"
                        for d, r in zip(decisions, subset)),
                }
            per_flag[flag].append(stats)
    print(f"## {n_stems} stems, seeds {seeds[0]}-{seeds[-1]}")
    print("| structural | cohort | abstain | safe exact |")
    print("|---|---|---|---|")
    for flag in (False, True):
        for cohort in ("compound", "simplex", "derivation"):
            def col(key):
                values = [s[cohort][key] for s in per_flag[flag]]
                return (f"{statistics.mean(values):.3f}"
                        f"±{statistics.stdev(values):.3f}")
            print(f"| {flag} | {cohort} | {col('abstain')} | "
                  f"{col('safe_exact')} |")


if __name__ == "__main__":
    evaluate(500, list(range(1, 11)))
    evaluate(2000, list(range(1, 11)))
    evaluate(8000, list(range(1, 6)))
