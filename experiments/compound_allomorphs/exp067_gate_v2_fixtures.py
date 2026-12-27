"""EXP067 guard v2: span-length and suffix-shape signals, fixtures only.

Follows the negative frequency-gate result. Tests whether the
unknown span's length or ending shape separates unknown
constituents from derivation hard negatives. Authored EXP064
generator shapes; no gold, no package change.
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

RULES = {
    "ungated": lambda span: True,
    "len<=3": lambda span: len(span) <= 3,
    "len<=4": lambda span: len(span) <= 4,
    "len<=5": lambda span: len(span) <= 5,
    "len<=6": lambda span: len(span) <= 6,
    "no_vowel_end": lambda span: not span.endswith(("a", "e", "i", "o", "u")),
    "len<=5_and_no_vowel_end": lambda span: len(span) <= 5
    and not span.endswith(("a", "e", "i", "o", "u")),
    "len<=4_and_no_vowel_end": lambda span: len(span) <= 4
    and not span.endswith(("a", "e", "i", "o", "u")),
}


def _unknown_span(analysis):
    for piece in analysis.pieces:
        if piece.lexeme is None:
            return piece.surface
    return ""


def _score(tokenizer, rows, rule):
    stats = {"unknown_exact": [], "known_exact": [],
             "simplex_partial": [], "derivation_partial": []}
    for row in rows:
        top = tokenizer.analyze(row["surface"])[0]
        accepted = top.status != "partial" or rule(_unknown_span(top))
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
        for name, rule in RULES.items():
            rows_out.append((name, _score(tokenizer, rows, rule)))
    print(f"## {n_stems} stems, seeds {seeds[0]}-{seeds[-1]}")
    print("| rule | unknown-constituent exact | known exact | "
          "simplex partial | derivation partial |")
    print("|---|---|---|---|---|")
    for name in RULES:
        subset = [r[1] for r in rows_out if r[0] == name]

        def col(key):
            values = [s[key] for s in subset]
            return f"{statistics.mean(values):.3f}±{statistics.stdev(values):.3f}"
        print(f"| {name} | {col('unknown_exact')} | {col('known_exact')} | "
              f"{col('simplex_partial')} | {col('derivation_partial')} |")


if __name__ == "__main__":
    print("# EXP067 guard v2 • authored fixtures")
    evaluate(500, list(range(1, 11)))
