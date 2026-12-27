"""EXP063 mechanics dry run on authored mock JSONL only.

Input: {"surface": str, "segments": [{"form": str, "lexeme": str,
        "kind": "root"|"binding"|"prefix"|"suffix"}, ...]}
This is not a gold execution or admission path. The admission record,
schema amendment, validation plan, secondary cohorts and independent
receipt auditor are still required before any gold run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import unicodedata
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from harness import (ARMS, FROZEN_PENALTIES, bootstrap_ci, make_tokenizer,
                     mcnemar_power_n, paired_diff, score_arm)

SPLIT_SALT = "EXP063-surface-v1|"
PRIMARY_ARMS = ["A0", "A1", "A2", "A3", "A4", "A5", "A6"]
DISCORDANCE = 0.06
# Mirrors tokenizer_engine.compounds._CONSONANTS; degemination only
# applies when the next lexeme starts with a consonant that duplicates
# the previous piece's final doubled consonant.
_CONSONANTS = frozenset("bcdfghjklmnpqrstvwxzBCDFGHJKLMNPQRSTVWXZ")


def split_of(surface: str) -> str:
    digest = hashlib.sha256((SPLIT_SALT + surface).encode()).digest()
    # Compare the full digest as a fraction of 2**256, without rounding.
    bucket = 100 * int.from_bytes(digest, "big") // (1 << 256)
    return "train" if bucket < 65 else "validation" if bucket < 80 else "test"


class Unalignable(ValueError):
    """The supplied forms cannot reconstruct the surface."""


def normalize(row: dict) -> dict:
    surface = row.get("surface")
    segments = row.get("segments")
    if (not isinstance(surface, str) or not surface or
            not unicodedata.is_normalized("NFC", surface) or
            not isinstance(segments, list) or not segments):
        raise ValueError("expected an NFC surface and a nonempty segment list")
    for segment in segments:
        if (not isinstance(segment, dict) or
                segment.get("kind") not in ("root", "binding", "prefix", "suffix") or
                any(not isinstance(segment.get(k), str) or not segment[k]
                    for k in ("lexeme", "form"))):
            raise ValueError("invalid segment")
    joined = "".join(s["form"] for s in segments)
    if row.get("case_insensitive_alignment"):
        # Gold conversion only: CoDeRooMor segment forms are lowercase
        # stems while the surface may carry an initial capital. Positions
        # are unaffected by case; the surface is still scored as-is.
        if joined.casefold() != surface.casefold():
            raise Unalignable("segments do not reconstruct surface")
    elif joined != surface:
        raise Unalignable("segments do not reconstruct surface")
    roots = [s for s in segments if s["kind"] == "root"]
    affixes = [s for s in segments if s["kind"] in ("prefix", "suffix")]
    bindings = [s["form"] for s in segments if s["kind"] == "binding"]
    if not roots:
        raise ValueError("expected at least one annotated root")
    # The gold converter supplies the mechanism cohort (WordForm); mock
    # rows derive it from root/affix structure.
    cohort = row.get("cohort")
    if cohort not in ("compound", "simplex", "derivation"):
        if len(roots) >= 2:
            cohort = "compound"
        elif affixes:
            cohort = "derivation"
        else:
            cohort = "simplex"
    boundaries, pos, seen_root = [], 0, False
    for i, segment in enumerate(segments):
        if segment["kind"] == "root":
            if seen_root:
                boundaries.append(pos)
            seen_root = True
        elif segment["kind"] == "binding":
            if (not seen_root or i + 1 == len(segments) or
                    segments[i + 1]["kind"] != "root"):
                # Gold rows can bind after a prefix or before a suffix;
                # inventory them as unalignable, never crash prepare().
                raise Unalignable("binding not between roots")
        pos += len(segment["form"])
    stratum = ("binding_" + "+".join(bindings)) if bindings else "direct"
    # Mechanism labels from the gold form/lexeme contrast (nonfinal roots
    # only). These name the transition family a row exercises; they are
    # derived from the annotation, never from a prediction. Guards mirror
    # the transitions CompoundTokenizer actually implements (lexeme length
    # >= 4 for vowel drops/replacement, a/e finals only, consonant
    # degemination), so a label means the corresponding arm could in
    # principle realise the form. A row may carry several labels; the
    # binding label and the root-transition label are independent.
    mechanisms = set()
    for i, segment in enumerate(segments):
        if segment["kind"] == "binding":
            mechanisms.add({"a": "a_link", "s": "s_link", "e": "e_link"}.get(
                segment["form"], "binding_" + segment["form"]))
        if segment["kind"] != "root" or i + 1 == len(segments):
            continue
        form, lexeme = segment["form"], segment["lexeme"]
        nxt = segments[i + 1]
        if len(lexeme) >= 4 and lexeme.endswith("a") and form in (
                lexeme[:-1] + "o", lexeme[:-1] + "u"):
            mechanisms.add("replace_final_a")
        elif len(lexeme) >= 4 and form == lexeme[:-1] \
                and lexeme[-1] in "ae":
            if nxt["kind"] == "binding" and nxt["form"] == "s" \
                    and lexeme[-1] == "e":
                mechanisms.add("drop_e_s")
            else:
                mechanisms.add("drop_final_vowel")
        if nxt["kind"] == "root" and len(nxt["lexeme"]) >= 2 \
                and nxt["form"] == nxt["lexeme"][1:] \
                and len(form) >= 2 and form[-1] == form[-2] \
                and nxt["lexeme"][0] == form[-1] \
                and nxt["lexeme"][0] in _CONSONANTS \
                and nxt["lexeme"][1] != nxt["lexeme"][0]:
            mechanisms.add("degemination")
    return {"surface": surface, "boundaries": tuple(boundaries),
            "lexemes": tuple(s["lexeme"] for s in roots),
            "cohort": cohort, "stratum": stratum,
            "mechanisms": tuple(sorted(mechanisms)),
            "split": split_of(surface)}


def _lexicon_forms(row):
    # CompoundTokenizer requires min_lexeme_length >= 2; single-character
    # training forms cannot enter the lexicon.
    return [form for form in (row["surface"], *row["lexemes"])
            if len(form) >= 2]


def build_lexicon(train_rows):
    """D2: training surfaces + annotated roots, weight 1 + train count."""
    counts = Counter()
    for row in train_rows:
        if row["split"] != "train":
            raise ValueError("only training rows may contribute to the lexicon")
        counts.update(_lexicon_forms(row))
    return {form: 1 + count for form, count in counts.items()}


def assert_no_leakage(rows, lexicon):
    # Recount independently. A held-out surface may legitimately be an
    # annotated training constituent, but no held-out counts may leak in.
    expected = Counter()
    for row in rows:
        if row["split"] != split_of(row["surface"]):
            raise AssertionError("incorrect surface partition")
        if row["split"] == "train":
            expected.update(_lexicon_forms(row))
    if lexicon != {form: count + 1 for form, count in expected.items()}:
        raise AssertionError("lexicon differs from training evidence")


def prepare(rows):
    train, held_out = [], {}
    inventory = Counter()
    ambiguous = set()
    for raw in rows:
        inventory["input_rows"] += 1
        try:
            row = normalize(raw)
        except Unalignable:
            inventory["unalignable"] += 1
            continue
        if row["split"] == "train":
            train.append(row)
            continue
        # Compare full annotations, including affixes and binding placements.
        surface = row["surface"]
        if surface in held_out:
            inventory["duplicate_rows"] += 1
            if held_out[surface][0] != raw["segments"]:
                ambiguous.add(surface)
        else:
            held_out[surface] = (raw["segments"], row)
    inventory["ambiguous_surfaces"] = len(ambiguous)
    eligible = [row for surface, (_, row) in sorted(held_out.items())
                if surface not in ambiguous]
    return train, eligible, dict(inventory)


def feasibility(test_rows):
    cohorts = Counter(r["cohort"] for r in test_rows)
    strata = Counter(r["stratum"] for r in test_rows
                     if r["cohort"] == "compound")
    # Per-family target support: a mechanism with fewer than 30 test
    # rows is diagnostic-only for its family (PROTOCOL_063). Rows may
    # carry several mechanisms, so counts overlap by design.
    mech_counts = Counter()
    for r in test_rows:
        if r["cohort"] == "compound":
            mech_counts.update(r.get("mechanisms", ()))
    compound_rows = cohorts["compound"]
    # Amendment A1 (AMENDMENT_063_2026-12-22): report the minimum
    # detectable delta at 80% power for the admitted cohort size, and
    # pre-register estimation framing below ~550 compound test rows.
    # McNemar normal approximation inverted: delta = (z_a + z_b) *
    # sqrt(p_discordant / n), EXP064 discordant-rate shape ~0.06.
    min_detectable_pp = None
    # Even unanimous wins on all discordant pairs cannot exceed the
    # discordant fraction. Below this support there is no feasible delta.
    if compound_rows >= mcnemar_power_n(DISCORDANCE, DISCORDANCE):
        min_detectable_pp = round(
            100 * (1.959964 + 0.841621) * (DISCORDANCE / compound_rows) ** 0.5, 2)
    return {
        "test_cohorts": dict(cohorts),
        "compound_strata": dict(strata),
        "floors_met": compound_rows >= 200 and cohorts["simplex"] >= 200,
        "strata_below_30": sorted(s for s, n in strata.items() if n < 30),
        "mechanisms": dict(sorted(mech_counts.items())),
        "mechanisms_below_30": sorted(
            m for m, n in mech_counts.items() if n < 30),
        "compound_test_rows": compound_rows,
        "minimum_detectable_delta_pp": min_detectable_pp,
        "framing": ("promotion_gating" if compound_rows >= 550
                    else "estimation"),
        "mcnemar_n_at_discordant_0.06": {
            f"{int(d*100)}pp": mcnemar_power_n(DISCORDANCE, d)
            for d in (0.01, 0.02, 0.03)},
    }


def threshold_census(primary, diagnostic):
    """Partition A5 compound errors using the paired A2 diagnostic.

    Only the ranked top eight are observed. Absence there does not rule
    out a lower-ranked path in the lattice.
    """
    counts = {"recovered_top1": 0, "already_in_top8": 0,
              "recovered_top8_only": 0, "outside_both_top8": 0}
    for row, unfiltered in zip(primary, diagnostic, strict=True):
        if (row["surface_hash"] != unfiltered["surface_hash"]
                or row["cohort"] != unfiltered["cohort"]):
            raise ValueError("misaligned threshold diagnostic")
        if row["cohort"] != "compound" or row["exact"]:
            continue
        if unfiltered["exact"]:
            counts["recovered_top1"] += 1
        elif row["oracle"]:
            counts["already_in_top8"] += 1
        elif unfiltered["oracle"]:
            counts["recovered_top8_only"] += 1
        else:
            counts["outside_both_top8"] += 1
    return counts


def derivation_guard(arms):
    """Amendment A3: derivation split increase over A0, alert above 5pp.

    Secondary guard only: an alert flags the family for explicit owner
    decision; it does not block promotion by itself.
    """
    base = arms["A0"]["derivation_split"]
    n = arms["A0"]["n_derivation"]
    per_arm, alerts = {}, []
    for arm in PRIMARY_ARMS:
        rate = arms[arm]["derivation_split"]
        # Recover the integer split counts from the shared cohort.
        # Compare exactly, including the strict boundary at 5pp.
        delta = (None if rate is None or base is None
                 else round(rate * n) - round(base * n))
        per_arm[arm] = {"derivation_split": rate,
                        "increase_over_A0_pp": 100 * delta / n if delta is not None else None}
        if delta is not None and 100 * delta > 5 * n:
            alerts.append(arm)
    return {"threshold_pp": 5.0, "n_derivation": n,
            "per_arm": per_arm, "alerts": alerts}


ROOT_SALT = "EXP063-root-v1|"


def root_bucket(lexeme: str) -> str:
    """Strict root-disjoint partition: same 65/80 fractions, root salt."""
    digest = hashlib.sha256((ROOT_SALT + lexeme).encode()).digest()
    bucket = 100 * int.from_bytes(digest, "big") // (1 << 256)
    return "train" if bucket < 65 else "validation" if bucket < 80 else "test"


def root_disjoint_rows(rows):
    """Admit a compound only if all its roots land in one root bucket.

    Returns (admitted, excluded_count). Simplex/derivation rows are
    not part of the root-disjoint compound diagnostic.
    """
    admitted, excluded = [], 0
    for row in rows:
        if row["cohort"] != "compound":
            continue
        buckets = {root_bucket(lexeme) for lexeme in row["lexemes"]}
        if len(buckets) == 1:
            admitted.append({**row, "root_split": next(iter(buckets))})
        else:
            excluded += 1
    return admitted, excluded


def error_census(per_row, rows, lexicon):
    """Classify A5 compound failures on observable evidence only.

    unknown_constituent: a gold lexeme is absent from the training
    lexicon. ranking: gold boundaries are in the top 8 but not top 1.
    coverage: gold not in the top 8 with all lexemes known (gold not
    in the lattice or unmodelled allomorph — indistinguishable from
    the top-8 window alone).
    """
    counts = {"unknown_constituent": 0, "ranking": 0, "coverage": 0}
    for outcome, row in zip(per_row, rows, strict=True):
        if row["cohort"] != "compound" or outcome["exact"]:
            continue
        if any(lexeme not in lexicon for lexeme in row["lexemes"]):
            counts["unknown_constituent"] += 1
        elif outcome["oracle"]:
            counts["ranking"] += 1
        else:
            counts["coverage"] += 1
    return counts


def _hash_rows(rows):
    for row in rows:
        row["surface_hash"] = hashlib.sha256(
            (SPLIT_SALT + row["surface"]).encode()).hexdigest()


def run_validation(rows):
    """Validation-only runs. Never reads test rows for scoring.

    All primary arms, the A2 diagnostic arm, a uniform-weight
    sensitivity (all weights 1), and the A5 penalty grid
    (edit_penalty x split_penalty) on the validation cohort only.
    """
    train, eligible, inventory = prepare(rows)
    validation = [r for r in eligible if r["split"] == "validation"]
    lexicon = build_lexicon(train)
    assert_no_leakage(train + eligible, lexicon)
    _hash_rows(validation)
    arms, per_arm_rows = {}, {}
    for arm in PRIMARY_ARMS:
        per_arm_rows[arm], arms[arm] = score_arm(
            make_tokenizer(lexicon, arm), validation)
    diagnostic_rows, diagnostic = score_arm(
        make_tokenizer(lexicon, "A5", {"unknown_score": -100.0}), validation)
    uniform = {form: 1 for form in lexicon}
    uniform_arms = {}
    for arm in ("A0", "A5"):
        _, uniform_arms[arm] = score_arm(make_tokenizer(uniform, arm),
                                         validation)
    grid = {}
    for edit in (0.0, 0.25, 0.5, 1.0, 1.5):
        for split in (1.0, 2.0, 3.0):
            _, metrics = score_arm(
                make_tokenizer(lexicon, "A5",
                               {"edit_penalty": edit,
                                "split_penalty": split}), validation)
            grid[f"edit={edit},split={split}"] = {
                "exact_boundary": metrics["exact_boundary"],
                "simplex_false_split": metrics["simplex_false_split"],
                "oracle_top8": metrics["oracle_top8"],
            }
    return {
        "format": "EXP063-validation-v1", "promotion_eligible": False,
        "status": "validation_only", "inventory": inventory,
        "lexicon_size": len(lexicon),
        "validation_cohorts": dict(Counter(
            r["cohort"] for r in validation)),
        "arms": arms, "diagnostic_A5_nothreshold": diagnostic,
        "uniform_weight_sensitivity": uniform_arms,
        "A5_penalty_grid": grid,
        "predictions": {**per_arm_rows,
                        "diagnostic_A5_nothreshold": diagnostic_rows},
    }


def run(rows, allow_underpowered=False):
    train, eligible, inventory = prepare(rows)
    test = [r for r in eligible if r["split"] == "test"]
    lexicon = build_lexicon(train)
    assert_no_leakage(train + eligible, lexicon)
    report = feasibility(test)
    receipt = {
        "format": "EXP063-mock-v4", "promotion_eligible": False,
        "inventory": inventory, "feasibility": report,
        "underpowered_override": (not report["floors_met"] and allow_underpowered
                                  and report["compound_test_rows"] > 0),
        "lexicon_size": len(lexicon),
        "split_counts": dict(Counter(r["split"] for r in train + eligible)),
    }
    if not report["floors_met"] and not receipt["underpowered_override"]:
        return {**receipt, "status": "underpowered_not_scored"}
    for row in test:
        row["surface_hash"] = hashlib.sha256(
            (SPLIT_SALT + row["surface"]).encode()).hexdigest()
    arms, per_arm_rows = {}, {}
    for arm in PRIMARY_ARMS:
        per_arm_rows[arm], arms[arm] = score_arm(
            make_tokenizer(lexicon, arm), test)
    # A2 diagnostic arm (amendment A2, accepted 2026-12-22); labelled,
    # cannot promote a family.
    diagnostic_rows, diagnostic = score_arm(
        make_tokenizer(lexicon, "A5", {"unknown_score": -100.0}), test)
    comparisons = {}
    for arm in PRIMARY_ARMS[1:]:
        diff = paired_diff(per_arm_rows["A0"], per_arm_rows[arm])
        comparisons[arm] = {
            **diff,
            "bootstrap_ci": bootstrap_ci(per_arm_rows["A0"],
                                         per_arm_rows[arm]),
        }
    # Strict root-disjoint diagnostic (not a promotion gate): A0 vs A5
    # on compounds whose roots all hash to the test bucket.
    rd_rows, rd_excluded = root_disjoint_rows(test)
    rd_test = [r for r in rd_rows if r["root_split"] == "test"]
    rd_arms = {}
    for arm in ("A0", "A5"):
        _, rd_arms[arm] = score_arm(make_tokenizer(lexicon, arm), rd_test)
    return {
        **receipt, "status": "scored", "arms": arms,
        "configurations": {arm: {**FROZEN_PENALTIES, **ARMS[arm], "max_parts": 8}
                           for arm in PRIMARY_ARMS},
        "diagnostic_A5_nothreshold": diagnostic,
        "A5_threshold_census": threshold_census(per_arm_rows["A5"], diagnostic_rows),
        "diagnostic_config": {"base": "A5", "unknown_score": -100.0,
                              "amendment": "AMENDMENT_063_2026-12-22 A2",
                              "cannot_promote": True},
        "derivation_guard": derivation_guard(arms),
        "paired_vs_A0": comparisons,
        "error_census_A5": error_census(per_arm_rows["A5"], test, lexicon),
        "root_disjoint": {"excluded_compounds": rd_excluded,
                          "test_support": len(rd_test), "arms": rd_arms},
        "predictions": {**per_arm_rows, "diagnostic_A5_nothreshold": diagnostic_rows},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True,
                        help="authored mock JSONL only")
    parser.add_argument("--out", required=True, help="receipt JSON path")
    parser.add_argument("--allow-underpowered", action="store_true")
    parser.add_argument("--phase", choices=("test", "validation"),
                        default="test",
                        help="validation runs validation-only checks")
    args = parser.parse_args(argv)
    with open(args.input, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    if args.phase == "validation":
        receipt = run_validation(rows)
    else:
        receipt = run(rows, allow_underpowered=args.allow_underpowered)
    with open(args.out, "x", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=1, ensure_ascii=False)
    cohorts = (receipt["validation_cohorts"] if "validation_cohorts"
               in receipt else receipt["feasibility"]["test_cohorts"])
    print(receipt["status"], cohorts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
