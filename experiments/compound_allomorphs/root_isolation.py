"""Root-isolation diagnostic for compound analysis (issue #167).

Splits rows by root *before* any lexicon is built, so a held-out
root cannot leak into training evidence. Audits that the lexicon
contains no held-out root, and separates failures into absent
constituent, missing candidate, ranking error and threshold
loss. Authored fixtures only; no gold data.
"""
from __future__ import annotations

from copy import copy
from itertools import combinations
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "real_swedish"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import build_lexicon  # noqa: E402
from harness import make_tokenizer  # noqa: E402
from preflight import family_bucket  # noqa: E402


class IsolationError(ValueError):
    pass


def root_split_rows(rows):
    """Assign each row to the single bucket shared by all its roots.

    Mixed-bucket rows are excluded and counted, never assigned.
    Returns (train, held_out, mixed_excluded).
    """
    train, held_out, mixed = [], [], 0
    for row in rows:
        buckets = {family_bucket(lex) for lex in row["lexemes"]}
        if not buckets:
            raise IsolationError("row lacks reviewed roots")
        if len(buckets) != 1:
            mixed += 1
            continue
        (train if next(iter(buckets)) == "train" else held_out).append(
            {**row, "split": next(iter(buckets))})
    return train, held_out, mixed


def assert_root_isolation(train_rows, held_out_rows, lexicon):
    """Audit the split and its actual lexical evidence before scoring."""
    roots = {k: set() for k in ("train", "validation", "test")}
    surfaces = {k: set() for k in roots}
    for rows, training in ((train_rows, True), (held_out_rows, False)):
        for row in rows:
            split = row["split"]
            if (split not in roots or (split == "train") != training
                    or {family_bucket(x) for x in row["lexemes"]} != {split}):
                raise IsolationError("wrong root partition")
            roots[split].update(row["lexemes"])
            surfaces[split].add(row["surface"])
    for a, b in combinations(roots, 2):
        if roots[a] & roots[b] or surfaces[a] & surfaces[b]:
            raise IsolationError("overlapping partitions")
    for group in ("validation", "test"):
        if (roots[group] | surfaces[group]).intersection(lexicon):
            raise IsolationError("held-out evidence in training lexicon")
    if lexicon != build_lexicon(train_rows):
        raise IsolationError("training lexicon does not reproduce")


def diagnose(tokenizer, lexicon, rows):
    """One outcome per compound. Only the score cutoff varies in the retry."""
    relaxed = copy(tokenizer)
    relaxed.unknown_score = -sys.float_info.max
    counts = Counter(dict.fromkeys(("exact", "absent_constituent", "missing_candidate",
                                   "ranking_error", "threshold_loss"), 0))
    for row in rows:
        if row["cohort"] != "compound":
            continue
        ranked = tokenizer.analyze(row["surface"], top_k=8)
        gold = tuple(row["boundaries"])

        def matches(analysis):
            return analysis.status == "recognized" and analysis.boundaries == gold

        if matches(ranked[0]):
            counts["exact"] += 1
        elif any(lex not in lexicon for lex in row["lexemes"]):
            counts["absent_constituent"] += 1
        elif any(map(matches, ranked[1:])):
            counts["ranking_error"] += 1
        elif any(map(matches, relaxed.analyze(row["surface"], top_k=8))):
            counts["threshold_loss"] += 1
        else:
            counts["missing_candidate"] += 1
    return dict(counts)


def threshold_losses(lexicon, rows, arm="A5"):
    return diagnose(make_tokenizer(lexicon, arm), lexicon, rows)["threshold_loss"]


def report(rows, arm="A5"):
    train, held, mixed = root_split_rows(rows)
    lexicon = build_lexicon(train)
    assert_root_isolation(train, held, lexicon)
    tokenizer = make_tokenizer(lexicon, arm)
    train_roots = {x for r in train for x in r["lexemes"]}
    held_roots = {x for r in held for x in r["lexemes"]}
    result = {"version": 1, "arm": arm, "train": len(train), "mixed": mixed,
              "root_overlap": len(train_roots & held_roots),
              "lexicon_root_overlap": len(held_roots.intersection(lexicon))}
    for group in ("validation", "test"):
        subset = [r for r in held if r["split"] == group]
        counts = diagnose(tokenizer, lexicon, subset)
        n = sum(r["cohort"] == "compound" for r in subset)
        if sum(counts.values()) != n:
            raise IsolationError("outcome count mismatch")
        result[group] = dict(rows=len(subset), compounds=n, failures=n-counts["exact"],
                             outcomes=counts)
    return result
