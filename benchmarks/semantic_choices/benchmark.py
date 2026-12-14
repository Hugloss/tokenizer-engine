"""SEM001: first-party Swedish semantic *choice* diagnostic and scorecard.

No predictor, dictionary, source-bank contents or gold-driven rules are bundled.
The scorer measures submitted choices on fixed, authored meaning contrasts; it
does not estimate independent real-world Swedish language understanding.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import TextIO

from tokenizer_engine.sense_fusion import find_mentions, word_spans
from tokenizer_engine.utf8 import decode_utf8, encode_utf8


CASES = Path(__file__).with_name("cases.jsonl")
# Deliberately pinned after the first-party cases were frozen before scorer work.
FROZEN_CASES_SHA256 = "51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689"
PHENOMENA = frozenset({
    "compound_interpretation", "literal_figurative", "sense_paraphrase",
})
CASE_KEYS = frozenset({
    "id", "group", "phenomenon", "language", "text", "focus", "occurrence",
    "candidate_a", "candidate_b", "gold_choice", "rationale",
})
PREDICTION_KEYS = frozenset({"id", "predicted_choice"})
LABELS = frozenset(("a", "b", None))
ID = re.compile(r"[a-z][a-z0-9-]{1,63}\Z")


def _safe_string(value: object, *, maximum: int) -> str:
    if type(value) is not str or not value.strip() or len(value) > maximum:
        raise ValueError("expected bounded nonempty string")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode scalar") from exc
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("control characters are forbidden")
    return value


def _records(stream: TextIO, *, keys: frozenset[str], maximum: int):
    count = 0
    for line in stream:
        if not line.strip():
            continue
        count += 1
        if count > maximum:
            raise ValueError("too many rows")
        try:
            item = json.loads(line)
        except (ValueError, TypeError) as exc:
            raise ValueError("invalid JSON row") from exc
        if type(item) is not dict or set(item) != keys:
            raise ValueError("unexpected record schema")
        yield item
    if not count:
        raise ValueError("empty input")


def _validate_case(case: dict) -> None:
    for key in ("id", "group"):
        if not ID.fullmatch(_safe_string(case[key], maximum=64)):
            raise ValueError("invalid case identifier/group")
    if case["phenomenon"] not in PHENOMENA or case["language"] != "sv":
        raise ValueError("unsupported benchmark phenomenon or language")
    text = _safe_string(case["text"], maximum=16000)
    focus = _safe_string(case["focus"], maximum=128)
    if not all(c.isalnum() or c == "_" for c in focus):
        raise ValueError("focus must be one whole word")
    if type(case["occurrence"]) is not int or case["occurrence"] < 0:
        raise ValueError("invalid focus ordinal")
    if case["gold_choice"] not in LABELS or type(case["gold_choice"]) not in (str, type(None)):
        raise ValueError("invalid gold choice")
    first = _safe_string(case["candidate_a"], maximum=256)
    second = _safe_string(case["candidate_b"], maximum=256)
    if first.casefold() == second.casefold():
        raise ValueError("identical meaning alternatives")
    _safe_string(case["rationale"], maximum=512)
    # Strict reversible original UTF-8 and Unicode codepoint offsets. This
    # validates the source, not a purported semantic prediction.
    original = encode_utf8(text)
    if decode_utf8(original.ids) != text:
        raise ValueError("reversible source failure")
    if (len(original.codepoint_byte_offsets) != len(text) + 1 or
            original.codepoint_byte_offsets[-1] != len(original.ids)):
        raise ValueError("invalid codepoint/byte evidence")
    matches = find_mentions(text, focus)
    if case["occurrence"] >= len(matches):
        raise ValueError("focus occurrence was not found")
    mention = matches[case["occurrence"]]
    if (text[mention.start:mention.end] != mention.surface or
            text[mention.start:mention.end].casefold() != focus.casefold() or
            original.codepoint_byte_offsets[mention.end] -
            original.codepoint_byte_offsets[mention.start] != len(mention.surface.encode("utf-8"))):
        raise ValueError("focus byte offset differs from source")
    if not any(w == mention for w in word_spans(text)):
        raise ValueError("focus not a genuine whole-word span")


def load_cases(stream: TextIO) -> tuple[dict, ...]:
    """Frozen public cohort: exactly 12 rows and 5/5/2 labels per phenomenon."""
    cases = tuple(_records(stream, keys=CASE_KEYS, maximum=36))
    ids = set()
    occurrences = set()
    counts: dict[str, Counter] = defaultdict(Counter)
    for case in cases:
        _validate_case(case)
        if case["id"] in ids:
            raise ValueError("duplicate case id")
        ids.add(case["id"])
        target = (case["text"], case["focus"].casefold(), case["occurrence"])
        if target in occurrences:
            raise ValueError("duplicated meaning focus")
        occurrences.add(target)
        counts[case["phenomenon"]][case["gold_choice"]] += 1
    if len(cases) != 36 or set(counts) != PHENOMENA or any(
        c["a"] != 5 or c["b"] != 5 or c[None] != 2
        for c in counts.values()
    ):
        raise ValueError("frozen phenotype counts or label balance changed")
    return cases


def load_predictions(stream: TextIO, identifiers: frozenset[str]) -> dict[str, str | None]:
    choices = {}
    for item in _records(stream, keys=PREDICTION_KEYS, maximum=len(identifiers)):
        identifier = item["id"]
        choice = item["predicted_choice"]
        if (type(identifier) is not str or identifier not in identifiers or
                identifier in choices):
            raise ValueError("unknown or duplicate prediction id")
        if type(choice) not in (str, type(None)) or choice not in LABELS:
            raise ValueError("invalid predicted meaning choice")
        choices[identifier] = choice
    if set(choices) != identifiers:
        raise ValueError("predictions must exactly cover every case")
    return choices


def _metrics(cases: tuple[dict, ...],
             predictions: dict[str, str | None]) -> dict:
    n = len(cases)
    clear = [c for c in cases if c["gold_choice"] is not None]
    ambiguous = [c for c in cases if c["gold_choice"] is None]
    selected = [c for c in clear if predictions[c["id"]] is not None]
    correct = sum(predictions[c["id"]] == c["gold_choice"] for c in cases)
    selected_correct = sum(predictions[c["id"]] == c["gold_choice"] for c in selected)
    ambiguous_correct = sum(predictions[c["id"]] is None for c in ambiguous)
    selected_wrong = len(selected) - selected_correct
    by_gold = {
        label: {
            "n": sum(c["gold_choice"] == label for c in cases),
            "correct": sum(c["gold_choice"] == label and predictions[c["id"]] == label
                           for c in cases),
        }
        for label in ("a", "b")
    }
    balanced_clear_accuracy = sum(by_gold[x]["correct"] / by_gold[x]["n"]
                                  for x in ("a", "b")) / 2 if (
        by_gold["a"]["n"] and by_gold["b"]["n"]) else None
    return {
        "n": n,
        "correct": correct,
        "exact_accuracy": correct / n,
        "clear_n": len(clear),
        "clear_correct": selected_correct,
        "clear_accuracy": selected_correct / len(clear) if clear else None,
        "clear_selected": len(selected),
        "clear_coverage": len(selected) / len(clear) if clear else None,
        "selected_accuracy": selected_correct / len(selected) if selected else None,
        "balanced_clear_accuracy": balanced_clear_accuracy,
        "abstention_n": len(ambiguous),
        "abstention_correct": ambiguous_correct,
        "abstention_accuracy": ambiguous_correct / len(ambiguous) if ambiguous else None,
        "wrong_selected_clear": selected_wrong,
        "unsafe_selected_ambiguous": len(ambiguous) - ambiguous_correct,
        "confident_errors": selected_wrong + len(ambiguous) - ambiguous_correct,
        "abstained_clear": len(clear) - len(selected),
        "by_gold": by_gold,
    }


def score(cases: tuple[dict, ...], predictions: dict[str, str | None], *,
          source_sha256: str) -> dict:
    """Full-denominator metrics. Abstention on every case cannot win."""
    if len(predictions) != len(cases) or set(predictions) != {c["id"] for c in cases}:
        raise ValueError("all fixed case IDs must be predicted exactly once")
    if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
        raise ValueError("invalid source fingerprint")
    by_kind = {
        phenomenon: _metrics(tuple(c for c in cases if c["phenomenon"] == phenomenon),
                             predictions)
        for phenomenon in sorted(PHENOMENA)
    }
    group_members: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for c in cases:
        group_members[c["phenomenon"], c["group"]].append(c)
    contrast_groups = [group for group in group_members.values()
                       if len({c["gold_choice"] for c in group}) >= 2]
    all_metrics = _metrics(cases, predictions)
    return {
        "status": "scored",
        "scope": "first_party_authored_fixed_semantic_choices_not_heldout_accuracy",
        "source_sha256": source_sha256,
        "overall": all_metrics,
        "per_phenomenon": by_kind,
        "macro_exact_accuracy": sum(x["exact_accuracy"] for x in by_kind.values()) /
                                len(by_kind),
        "contrast_groups": len(contrast_groups),
        "contrast_groups_exact": sum(
            all(predictions[c["id"]] == c["gold_choice"] for c in group)
            for group in contrast_groups
        ),
    }


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SEM001 authored semantic accuracy probe")
    parser.add_argument("mode", choices=("validate", "baselines", "score"))
    parser.add_argument("--predictions",
                        help="External JSONL with id and predicted_choice (a, b or null)")
    args = parser.parse_args(argv)
    if (args.mode == "score") != bool(args.predictions):
        parser.error("--predictions is required for score and forbidden otherwise")
    try:
        raw = CASES.read_bytes()
        source_sha256 = sha256(raw).hexdigest()
        if source_sha256 != FROZEN_CASES_SHA256:
            raise ValueError("frozen SEM001 source identity changed; version the benchmark")
        with CASES.open(encoding="utf-8") as stream:
            cases = load_cases(stream)
        if args.mode == "validate":
            output = {
                "status": "valid", "n": len(cases),
                "source_sha256": source_sha256,
                "phenomena": {name: 12 for name in sorted(PHENOMENA)},
                "gold_balance_each": {"a": 5, "b": 5, "abstain": 2},
            }
        elif args.mode == "baselines":
            output = {
                "status": "scored_baselines",
                "models": {
                    name: score(cases, {c["id"]: choice for c in cases},
                                source_sha256=source_sha256)
                    for name, choice in (("always_a", "a"), ("always_b", "b"),
                                         ("abstain_all", None))
                }
            }
        else:
            with Path(args.predictions).open(encoding="utf-8") as stream:
                choices = load_predictions(stream, frozenset(c["id"] for c in cases))
            output = score(cases, choices, source_sha256=source_sha256)
        print(json.dumps(output, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False))
        return 0
    except (ValueError, TypeError, UnicodeError, OSError) as exc:
        # This command operates only on public examples, not private bank data.
        print("SEM001 input rejected: " + type(exc).__name__ + ": " + str(exc),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
