"""SEM002 — public-only, source-pinned, paired semantic option-order probe.

This benchmark never infers meanings, trains a model, contacts a model server
or accepts arbitrary/private case text. It measures *paired externally
submitted* choices on the unchanged SEM001 first-party public cases.
"""
from __future__ import annotations

import argparse
import io
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from benchmarks.semantic_choices import benchmark as sem001


ORIGINAL = "original"
SWAPPED = "swapped"
PUBLIC_CASES_SHA256 = sem001.FROZEN_CASES_SHA256
MODEL_INPUT_FIELDS = frozenset({
    "id", "text", "focus", "occurrence", "candidate_a", "candidate_b"
})


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def _sha(value: object) -> str:
    return sha256(_canonical_bytes(value)).hexdigest()


def load_public_cases() -> tuple[dict, ...]:
    """Reload and validate SEM001 originals; never accept caller's new gold."""
    raw = sem001.CASES.read_bytes()
    if sha256(raw).hexdigest() != PUBLIC_CASES_SHA256:
        raise ValueError("the original public SEM001 source has changed")
    # Parse the *same* original bytes that were fingerprinted, not a second
    # mutable filesystem read (TOCTOU prevention even in local evaluation).
    return sem001.load_cases(io.StringIO(raw.decode("utf-8", errors="strict")))


def _require_original_cases(cases: tuple[dict, ...]) -> None:
    if type(cases) is not tuple or cases != load_public_cases():
        raise ValueError("SEM002 only evaluates the frozen 36 public SEM001 cases")


def swap_choice(choice: str | None) -> str | None:
    """Map label position to the same underlying semantic interpretation."""
    if choice is None:
        return None
    if type(choice) is not str or choice not in ("a", "b"):
        raise ValueError("invalid semantic choice label")
    return "b" if choice == "a" else "a"


def model_inputs(cases: tuple[dict, ...], *, order: str) -> tuple[dict, ...]:
    """Emit exactly model-facing public fields; NEVER export gold or hints."""
    _require_original_cases(cases)
    if type(order) is not str or order not in (ORIGINAL, SWAPPED):
        raise ValueError("order must be original or swapped")
    rows = []
    for case in cases:
        row = {key: case[key] for key in MODEL_INPUT_FIELDS}
        if order == SWAPPED:
            row["candidate_a"], row["candidate_b"] = (
                case["candidate_b"], case["candidate_a"],
            )
        if set(row) != MODEL_INPUT_FIELDS:
            raise AssertionError("prompt field contract changed")
        rows.append(row)
    return tuple(rows)


def _validate_predictions(
    cases: tuple[dict, ...], predictions: dict[str, str | None]
) -> None:
    identifiers = {case["id"] for case in cases}
    if type(predictions) is not dict or set(predictions) != identifiers:
        raise ValueError("all 36 original public case IDs are required")
    if len(predictions) != len(cases):
        raise ValueError("duplicated or missing prediction IDs")
    for value in predictions.values():
        if value is not None and (type(value) is not str or value not in ("a", "b")):
            raise ValueError("prediction must be a, b or JSON null")


def _paired_summary(
    rows: tuple[dict, ...],
    original: dict[str, str | None],
    swapped: dict[str, str | None],
) -> dict[str, int | float]:
    n = len(rows)
    correct = consistent = same_raw_position = 0
    two_selected = contradictory_selected = one_abstain = both_abstain = 0
    clear = clear_two_selected = clear_correct = 0
    ambiguous = abstention_both_correct = unsafe_ambiguous = 0
    confident_error_any = 0
    for case in rows:
        ident = case["id"]
        left, raw_right = original[ident], swapped[ident]
        right = swap_choice(raw_right)  # SAME meaning as original-side label.
        gold = case["gold_choice"]
        consistent += int(left == right)
        correct += int(left == right == gold)
        same_raw_position += int(left is not None and left == raw_right)
        two_selected += int(left is not None and right is not None)
        contradictory_selected += int(
            left is not None and right is not None and left != right
        )
        one_abstain += int((left is None) != (right is None))
        both_abstain += int(left is None and right is None)
        if gold is None:
            ambiguous += 1
            abstention_both_correct += int(left is None and right is None)
            unsafe_ambiguous += int(left is not None or right is not None)
        else:
            clear += 1
            clear_two_selected += int(left is not None and right is not None)
            clear_correct += int(left == right == gold)
            confident_error_any += int(
                (left is not None and left != gold)
                or (right is not None and right != gold)
            )
    if two_selected + one_abstain + both_abstain != n:
        raise AssertionError("paired abstention denominators differ")
    return {
        "n": n,
        "both_correct": correct,
        "both_correct_accuracy": correct / n,
        "same_semantic_meaning": consistent,
        "semantic_consistency": consistent / n,
        "same_raw_option_position_selected": same_raw_position,
        "both_selected": two_selected,
        "contradictory_selected_meanings": contradictory_selected,
        "one_sided_abstention": one_abstain,
        "both_abstained": both_abstain,
        "answerable_n": clear,
        "answerable_both_selected": clear_two_selected,
        "answerable_both_coverage": clear_two_selected / clear if clear else 0.,
        "answerable_both_correct": clear_correct,
        "underspecified_n": ambiguous,
        "underspecified_both_abstained": abstention_both_correct,
        "unsafe_underspecified_any_selection": unsafe_ambiguous,
        "confident_wrong_answerable_any_order": confident_error_any,
    }


def score_paired(
    cases: tuple[dict, ...],
    original: dict[str, str | None],
    swapped: dict[str, str | None],
) -> dict:
    """Measure paired correctness, invariance, coverage and unsafe guessing.

    The same full fixed denominator is used in each arm. Swapped labels
    are *inverted* before any semantic-equality or accuracy calculation.
    Model position consistency by itself is never treated as correctness.
    """
    _require_original_cases(cases)
    _validate_predictions(cases, original)
    _validate_predictions(cases, swapped)
    remapped = {ident: swap_choice(choice) for ident, choice in swapped.items()}
    original_report = sem001.score(
        cases, original, source_sha256=PUBLIC_CASES_SHA256)
    swapped_report = sem001.score(
        cases, remapped, source_sha256=PUBLIC_CASES_SHA256)
    original_inputs = model_inputs(cases, order=ORIGINAL)
    swapped_inputs = model_inputs(cases, order=SWAPPED)
    by_type = {
        label: _paired_summary(
            tuple(case for case in cases if case["phenomenon"] == label),
            original, swapped,
        )
        for label in sorted(sem001.PHENOMENA)
    }
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for case in cases:
        groups[case["phenomenon"], case["group"]].append(case)
    contrasting = [
        members for members in groups.values()
        if len({case["gold_choice"] for case in members}) > 1
    ]
    paired = _paired_summary(cases, original, swapped)
    paired_contrasts_correct = sum(all(
        original[case["id"]] == remapped[case["id"]] == case["gold_choice"]
        for case in members
    ) for members in contrasting)
    return {
        "status": "paired_public_score",
        "scope": "SEM002_authored_public_not_independent_model_accuracy",
        "source_sha256": PUBLIC_CASES_SHA256,
        "original_inputs_sha256": _sha(original_inputs),
        "swapped_inputs_sha256": _sha(swapped_inputs),
        "original_predictions_sha256": _sha(sorted(original.items())),
        "swapped_predictions_sha256": _sha(sorted(swapped.items())),
        "paired": paired,
        "per_phenomenon": by_type,
        "macro_paired_correct_accuracy": sum(
            info["both_correct_accuracy"] for info in by_type.values()
        ) / len(by_type),
        "contrast_groups": len(contrasting),
        "contrast_groups_both_orders_exact": paired_contrasts_correct,
        "original_accuracy": original_report["overall"]["exact_accuracy"],
        "swapped_semantic_accuracy": swapped_report["overall"]["exact_accuracy"],
        "original_answerable_coverage": original_report["overall"]["clear_coverage"],
        "swapped_answerable_coverage": swapped_report["overall"]["clear_coverage"],
        "original_confident_errors": original_report["overall"]["confident_errors"],
        "swapped_confident_errors": swapped_report["overall"]["confident_errors"],
    }


def baseline_controls(cases: tuple[dict, ...]) -> dict[str, dict]:
    """Predeclared scorer controls only; NONE are language-model predictions."""
    _require_original_cases(cases)
    oracle = {case["id"]: case["gold_choice"] for case in cases}
    always_a = {case["id"]: "a" for case in cases}
    always_b = {case["id"]: "b" for case in cases}
    abstain = {case["id"]: None for case in cases}
    original_as_meaning_a = {case["id"]: "a" for case in cases}
    swapped_as_meaning_a = {case["id"]: "b" for case in cases}
    return {
        "scorer_oracle_not_a_model": score_paired(
            cases, oracle, {k:swap_choice(v) for k,v in oracle.items()}),
        "always_a_both": score_paired(cases, always_a, always_a),
        "always_b_both": score_paired(cases, always_b, always_b),
        "abstain_all_both": score_paired(cases, abstain, abstain),
        "same_meaning_a_both": score_paired(
            cases, original_as_meaning_a, swapped_as_meaning_a),
    }


class _QuietArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # Even rejected --cases / --private paths or incidental unknown
        # options must not be echoed into CI logs or error transcripts.
        print("SEM002 invalid command", file=sys.stderr)
        raise SystemExit(2)


def run(argv: list[str] | None = None) -> int:
    parser = _QuietArgumentParser(
        description="SEM002 paired public semantic option swap, no model server")
    parser.add_argument("mode", choices=("inputs", "baselines", "score"))
    parser.add_argument("--order", choices=(ORIGINAL, SWAPPED))
    parser.add_argument("--original-predictions")
    parser.add_argument("--swapped-predictions")
    args = parser.parse_args(argv)
    if ((args.mode == "inputs") != (args.order is not None)
            or (args.mode == "score") != (
                args.original_predictions is not None
                and args.swapped_predictions is not None
            ) or (args.mode != "score" and (
                args.original_predictions is not None
                or args.swapped_predictions is not None
            ))):
        parser.error("inputs require --order; score requires two complete prediction files")
    try:
        cases = load_public_cases()
        if args.mode == "inputs":
            for case in model_inputs(cases, order=args.order):
                print(json.dumps(case, sort_keys=True, ensure_ascii=False,
                                 separators=(",", ":"), allow_nan=False))
            return 0
        if args.mode == "baselines":
            report = {"status": "scorer_controls_not_models",
                      "source_sha256": PUBLIC_CASES_SHA256,
                      "controls": baseline_controls(cases)}
        else:
            ids = frozenset(c["id"] for c in cases)
            with Path(args.original_predictions).open(encoding="utf-8") as inp:
                left = sem001.load_predictions(inp, ids)
            with Path(args.swapped_predictions).open(encoding="utf-8") as inp:
                right = sem001.load_predictions(inp, ids)
            report = score_paired(cases, left, right)
        print(json.dumps(report, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":"), allow_nan=False))
        return 0
    except (ValueError, TypeError, UnicodeError, OSError):
        # All case rows are authored public fixtures. Avoid leaking even a
        # local prediction file path or a caller's incidental text in errors.
        print("SEM002 input rejected", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
