"""Arm definitions and scoring shared by EXP063 (gold) and EXP064 (synthetic).

A row is a mapping with keys: surface, boundaries (tuple of codepoint
positions), lexemes (tuple), cohort ('compound' | 'simplex' | 'derivation'),
stratum (free-form label). The harness knows nothing about where rows came
from; EXP063 feeds it admitted gold rows, EXP064 feeds it generated rows.
"""
from __future__ import annotations

import math
import random
import time

from tokenizer_engine.compounds import CompoundTokenizer

# Arm name -> CompoundTokenizer flag overrides beyond the current default
# (allow_s and allow_drop_e_s on, everything else off). Matches PROTOCOL_063.
ARMS = {
    "A0": {},
    "A1": {"allow_a": True},
    "A2": {"allow_drop_final_vowel": True},
    "A3": {"allow_replace_final_a": True},
    "A4": {"allow_degemination": True},
    "A5": {"allow_a": True, "allow_drop_final_vowel": True,
           "allow_replace_final_a": True, "allow_degemination": True},
    "A6": {"allow_a": True, "allow_drop_final_vowel": True,
           "allow_replace_final_a": True, "allow_degemination": True,
           "allow_e": True},
    "A7": {"allow_a": True, "allow_drop_final_vowel": True,
           "allow_replace_final_a": True, "allow_degemination": True,
           "allow_head_inflection": True},
}

FROZEN_PENALTIES = {"split_penalty": 2.0, "linker_penalty": 0.8,
                    "edit_penalty": 0.5, "whole_bonus": 1.5,
                    "unknown_score": 0.0}


def make_tokenizer(lexicon, arm, penalties=None):
    params = dict(FROZEN_PENALTIES)
    if penalties:
        params.update(penalties)
    return CompoundTokenizer(lexicon, max_parts=8, **params, **ARMS[arm])


def score_arm(tokenizer, rows):
    """Per-row outcomes plus aggregates for one arm over all cohorts."""
    per_row = []
    started = time.perf_counter()
    for row in rows:
        ranked = tokenizer.analyze(row["surface"], top_k=8)
        top = ranked[0]
        if not all(a.verify_round_trip() for a in ranked):
            raise AssertionError("analysis failed UTF-8 round trip")
        gold = tuple(row["boundaries"])
        exact = top.boundaries == gold and top.status == "recognized"
        oracle = any(a.boundaries == gold and a.status == "recognized"
                     for a in ranked)
        gold_set, pred_set = set(gold), set(top.boundaries)
        decision = tokenizer.decide(row["surface"])
        per_row.append({
            "cohort": row["cohort"], "stratum": row["stratum"],
            "mechanisms": tuple(row.get("mechanisms", ())),
            "exact": exact, "oracle": oracle,
            "unknown": top.status != "recognized",
            "split": len(top.pieces) > 1 and top.status == "recognized",
            "tp": len(gold_set & pred_set), "fp": len(pred_set - gold_set),
            "fn": len(gold_set - pred_set),
            "lexeme_exact": tuple(p.lexeme for p in top.pieces)
                            == tuple(row["lexemes"]),
            "abstained": decision.abstained,
            "decide_exact": decision.safe.boundaries == gold
                            and decision.safe.status == "recognized",
            "round_trip": top.verify_round_trip(),
        })
        if "surface_hash" in row:
            per_row[-1].update(
                surface_hash=row["surface_hash"], gold_boundaries=gold,
                ranked=[{"status": a.status, "boundaries": a.boundaries}
                        for a in ranked],
                safe_boundaries=decision.safe.boundaries,
            )
    elapsed = time.perf_counter() - started
    return per_row, aggregate(per_row, elapsed)


def aggregate(per_row, elapsed=0.0):
    def cohort(name):
        return [r for r in per_row if r["cohort"] == name]

    def rate(rows, key):
        return sum(r[key] for r in rows) / len(rows) if rows else None

    compounds, simplex, derivations = (cohort("compound"), cohort("simplex"),
                                       cohort("derivation"))
    tp = sum(r["tp"] for r in compounds)
    fp = sum(r["fp"] for r in compounds)
    fn = sum(r["fn"] for r in compounds)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    strata = {}
    for r in compounds:
        strata.setdefault(r["stratum"], []).append(r)
    # Per-family target-stratum results (PROTOCOL_063). A compound row
    # may exhibit several mechanisms, so mechanism groups overlap and
    # do not partition the compound cohort.
    mechanisms = {}
    for r in compounds:
        for name in r.get("mechanisms", ()):
            mechanisms.setdefault(name, []).append(r)
    return {
        "n_compound": len(compounds), "n_simplex": len(simplex),
        "n_derivation": len(derivations),
        "exact_boundary": rate(compounds, "exact"),
        "oracle_top8": rate(compounds, "oracle"),
        "lexeme_exact": rate(compounds, "lexeme_exact"),
        "boundary_precision": precision, "boundary_recall": recall,
        "boundary_f1": (2 * precision * recall / (precision + recall)
                        if precision + recall else 0.0),
        "unknown_rate": rate(compounds, "unknown"),
        "simplex_false_split": rate(simplex, "split"),
        "derivation_split": rate(derivations, "split"),
        "abstention_rate": rate(per_row, "abstained"),
        "decide_exact_compound": rate(compounds, "decide_exact"),
        "round_trip_rate": rate(per_row, "round_trip"),
        "seconds": elapsed,
        "strata": {name: {"n": len(rs), "exact": rate(rs, "exact"),
                          "oracle": rate(rs, "oracle")}
                   for name, rs in sorted(strata.items())},
        "mechanisms": {name: {"n": len(rs), "exact": rate(rs, "exact"),
                              "oracle": rate(rs, "oracle")}
                       for name, rs in sorted(mechanisms.items())},
    }


def _pairs(per_row_a, per_row_b):
    for a, b in zip(per_row_a, per_row_b, strict=True):
        if (a["cohort"] != b["cohort"] or
                a.get("surface_hash") != b.get("surface_hash")):
            raise ValueError("misaligned paired outcomes")
        yield a, b


def paired_diff(per_row_a, per_row_b, cohort="compound"):
    """Gain/loss/tie counts of arm B over arm A on exact boundaries."""
    gain = loss = tie = 0
    for a, b in _pairs(per_row_a, per_row_b):
        if a["cohort"] != cohort:
            continue
        if b["exact"] and not a["exact"]:
            gain += 1
        elif a["exact"] and not b["exact"]:
            loss += 1
        else:
            tie += 1
    return {"gain": gain, "loss": loss, "tie": tie}


def bootstrap_ci(per_row_a, per_row_b, cohort="compound", resamples=10000,
                 seed=63):
    diffs = [int(b["exact"]) - int(a["exact"])
             for a, b in _pairs(per_row_a, per_row_b) if a["cohort"] == cohort]
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n
                   for _ in range(resamples))
    return {"mean": sum(diffs) / n, "lo": means[int(0.025 * resamples)],
            "hi": means[int(0.975 * resamples) - 1], "n": n}


def mcnemar_power_n(discordant_rate, delta, alpha=0.05, power=0.80):
    """Approximate paired-sample size to detect an exact-accuracy delta.

    Normal approximation for McNemar: n = (z_a + z_b)^2 * p_d / delta^2,
    where p_d is the discordant-pair rate. Returns None when the requested
    delta exceeds the discordant rate (undetectable at any n under the
    observed discordance structure).
    """
    if delta <= 0 or discordant_rate <= 0 or delta > discordant_rate:
        return None
    z_alpha = 1.959964  # two-sided 0.05
    z_power = 0.841621  # 0.80
    if alpha != 0.05 or power != 0.80:
        raise ValueError("only alpha=0.05, power=0.80 tabulated")
    return math.ceil((z_alpha + z_power) ** 2 * discordant_rate / delta ** 2)
