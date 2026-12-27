"""EXP067 constituent-evidence gate: authored fixtures only.

EXP067 showed a global unknown-span penalty cannot separate
unknown constituents from derivation hard negatives on gold.
This fixture study tests the suggested alternative before any
package change: accept a partial analysis only when at least
one known piece is lexically strong (lexicon weight >= gate).
Synthetic EXP064 generator shapes; no Swedish or gold claim.
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from generator import generate  # noqa: E402
from harness import ARMS  # noqa: E402
from tokenizer_engine.compounds import CompoundTokenizer  # noqa: E402

GATES = (1.0, 2.0, 3.0, 5.0, 10.0, float("inf"))


def _strong_known(analysis, lexicon, gate):
    return any(piece.lexeme is not None
               and lexicon.get(piece.lexeme, 0.0) >= gate
               for piece in analysis.pieces)


def _score(tokenizer, lexicon, rows, gate):
    stats = {"unknown_exact": [], "known_exact": [],
             "simplex_partial": [], "derivation_partial": []}
    for row in rows:
        top = tokenizer.analyze(row["surface"])[0]
        accepted = top.status != "partial" or _strong_known(
            top, lexicon, gate)
        exact = (top.boundaries == tuple(row["boundaries"])
                 and top.status in ("recognized", "partial") and accepted)
        if row["cohort"] == "compound":
            key = ("unknown_exact" if "unknown_constituent"
                   in row["stratum"] else "known_exact")
            stats[key].append(exact)
        elif row["cohort"] == "simplex":
            stats["simplex_partial"].append(
                top.status == "partial" and accepted)
        else:
            stats["derivation_partial"].append(
                top.status == "partial" and accepted)
    return {k: statistics.mean(v) for k, v in stats.items()}


def evaluate(n_stems, seeds):
    rows_out = []
    for seed in seeds:
        lexicon, rows = generate(seed * 100003 + n_stems, n_stems,
                                 n_train_compounds=max(4000, 2 * n_stems),
                                 version=2)
        tokenizer = CompoundTokenizer(
            lexicon, max_parts=8, **ARMS["A7"],
            allow_unknown_span=True, unknown_span_penalty=0.0,
            unknown_span_per_char=0.05)
        for gate in GATES:
            rows_out.append((gate, _score(tokenizer, lexicon, rows, gate)))
    print(f"## {n_stems} stems, seeds {seeds[0]}-{seeds[-1]}")
    print("| gate | unknown-constituent exact | known exact | "
          "simplex partial | derivation partial |")
    print("|---|---|---|---|---|")
    for gate in GATES:
        subset = [r[1] for r in rows_out if r[0] == gate]

        def col(key):
            values = [s[key] for s in subset]
            return f"{statistics.mean(values):.3f}±{statistics.stdev(values):.3f}"
        label = "inf (reject all)" if gate == float("inf") else str(gate)
        print(f"| {label} | {col('unknown_exact')} | {col('known_exact')} | "
              f"{col('simplex_partial')} | {col('derivation_partial')} |")


if __name__ == "__main__":
    print("# EXP067 constituent-evidence gate • authored fixtures")
    evaluate(500, list(range(1, 11)))
