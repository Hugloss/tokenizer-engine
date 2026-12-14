"""Authored contextual-meaning probes and private, text-only integrity gate.

No trained semantic predictor is bundled. External predictions must be supplied
explicitly, and private text is never included in the output, even on failure.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from tokenizer_engine.sense_fusion import find_mentions, word_spans
from tokenizer_engine.utf8 import decode_utf8, encode_utf8

PUBLIC_CASES = Path(__file__).with_name("cases.jsonl")
MAX_ROWS = 20_000
MAX_CHARS = 16_000
REQUIRED_FIELDS = frozenset({"id", "group", "phenomenon", "language", "text",
                             "focus", "occurrence", "gold_sense", "rationale"})


def _rows(stream, *, required_fields: frozenset[str]):
    seen = 0
    for number, line in enumerate(stream, start=1):
        if not line.strip():
            continue
        seen += 1
        if seen > MAX_ROWS:
            raise ValueError("too many records")
        try:
            value = json.loads(line)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"invalid JSON on record {number}") from exc
        if not isinstance(value, dict) or set(value) != required_fields:
            raise ValueError(f"invalid schema on record {number}")
        yield value
    if not seen:
        raise ValueError("empty benchmark input")


def _text_integrity(text: str) -> None:
    if type(text) is not str or not text.strip() or len(text) > MAX_CHARS:
        raise ValueError("text must be a nonempty bounded string")
    # The package's existing byte codec and Unicode-word spans are exercised
    # without semantic labels, model inference or copying text into outputs.
    raw = encode_utf8(text)
    if decode_utf8(raw.ids) != text:
        raise ValueError("UTF-8 roundtrip failed")
    offsets = raw.codepoint_byte_offsets
    if len(offsets) != len(text) + 1 or offsets[0] != 0 or offsets[-1] != len(raw.ids):
        raise ValueError("invalid byte offsets")
    for i, char in enumerate(text):
        if bytes(raw.ids[offsets[i]:offsets[i + 1]]) != char.encode("utf-8"):
            raise ValueError("invalid codepoint-to-byte mapping")
    for span in word_spans(text):
        if text[span.start:span.end] != span.surface:
            raise ValueError("word span differs from source")
        if bytes(raw.ids[offsets[span.start]:offsets[span.end]]) != span.surface.encode("utf-8"):
            raise ValueError("word span byte mapping differs from source")


def _check_case(record: dict) -> None:
    for key in ("id", "group", "phenomenon", "focus", "rationale"):
        val = record[key]
        if type(val) is not str or not val.strip() or len(val) > 512:
            raise ValueError("invalid benchmark annotation")
    if record["language"] not in ("sv", "en"):
        raise ValueError("unsupported benchmark language")
    if type(record["occurrence"]) is not int or record["occurrence"] < 0:
        raise ValueError("invalid occurrence index")
    gold = record["gold_sense"]
    if gold is not None and (type(gold) is not str or not gold or not gold.isascii()
                             or not all(c.islower() or c.isdigit() or c == "_" for c in gold)):
        raise ValueError("invalid gold label")
    if record["phenomenon"] == "underspecified" and gold is not None:
        raise ValueError("underspecified cases must require abstention")
    _text_integrity(record["text"])
    focus = record["focus"]
    occurrences = find_mentions(record["text"], focus)
    if record["occurrence"] >= len(occurrences):
        raise ValueError("focus word occurrence was not found")
    chosen = occurrences[record["occurrence"]]
    if record["text"][chosen.start:chosen.end].casefold() != focus.casefold():
        raise ValueError("focus span mismatch")


def load_cases(stream) -> tuple[dict, ...]:
    result = tuple(_rows(stream, required_fields=REQUIRED_FIELDS))
    identifiers = set()
    targets = set()
    for record in result:
        _check_case(record)
        if record["id"] in identifiers:
            raise ValueError("duplicate case identifier")
        identifiers.add(record["id"])
        target = (record["text"], record["focus"].casefold(), record["occurrence"])
        if target in targets:
            raise ValueError("duplicate focus occurrence")
        targets.add(target)
    # Gold labels must be internally stable within a contrast group; a group
    # is not itself a train/test split or a proof of semantic correctness.
    return result


def load_predictions(stream, case_ids: set[str]) -> dict[str, str | None]:
    predictions = {}
    for record in _rows(stream, required_fields=frozenset({"id", "predicted_sense"})):
        identifier, sense = record["id"], record["predicted_sense"]
        if type(identifier) is not str or identifier not in case_ids or identifier in predictions:
            raise ValueError("unknown or duplicated prediction identifier")
        if sense is not None and (type(sense) is not str or not sense or not sense.isascii()
                                  or not all(c.islower() or c.isdigit() or c == "_" for c in sense)):
            raise ValueError("invalid predicted label")
        predictions[identifier] = sense
    if set(predictions) != case_ids:
        raise ValueError("predictions must exactly cover the full benchmark")
    return predictions


def score(cases: tuple[dict, ...], predictions: dict[str, str | None], *, private: bool) -> dict:
    if len(predictions) != len(cases) or set(predictions) != {c["id"] for c in cases}:
        raise ValueError("predictions must cover all cases")
    clear = [c for c in cases if c["gold_sense"] is not None]
    ambiguous = [c for c in cases if c["gold_sense"] is None]
    correct = sum(predictions[c["id"]] == c["gold_sense"] for c in cases)
    selected = [c for c in clear if predictions[c["id"]] is not None]
    out = {
        "status": "scored", "n": len(cases), "correct": correct,
        "exact_accuracy": correct / len(cases),
        "unambiguous_n": len(clear),
        "unambiguous_accuracy": (sum(predictions[c["id"]] == c["gold_sense"] for c in clear)
                                 / len(clear) if clear else None),
        "unambiguous_coverage": len(selected) / len(clear) if clear else None,
        "selective_accuracy": (sum(predictions[c["id"]] == c["gold_sense"] for c in selected)
                               / len(selected) if selected else None),
        "abstention_controls_n": len(ambiguous),
        "abstention_accuracy": (sum(predictions[c["id"]] is None for c in ambiguous)
                                / len(ambiguous) if ambiguous else None),
    }
    if not private:
        groups = defaultdict(list)
        for case in cases:
            groups[case["group"]].append(case)
        contrasts = [rows for rows in groups.values()
                     if len({c["gold_sense"] for c in rows}) > 1]
        out["contrast_groups"] = len(contrasts)
        out["contrast_groups_exact"] = sum(
            all(predictions[c["id"]] == c["gold_sense"] for c in rows)
            for rows in contrasts
        )
    return out


def integrity(stream) -> dict:
    count = 0
    for record in _rows(stream, required_fields=frozenset({"text"})):
        _text_integrity(record["text"])
        count += 1
    return {"status": "pass", "checked": count}


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="First-party contextual benchmark; no model included")
    parser.add_argument("mode", choices=("validate", "score", "integrity"))
    parser.add_argument("--cases", help="private JSONL path or '-' for streamed private integrity checks")
    parser.add_argument("--predictions", help="JSONL of {id,predicted_sense}, including null abstentions")
    parser.add_argument("--private", action="store_true", help="suppress content, identifiers and error details")
    args = parser.parse_args(argv)
    if args.mode == "integrity":
        if not args.private or not args.cases or args.predictions:
            parser.error("integrity requires --private --cases FILE_OR_DASH and no predictions")
    elif args.cases and not args.private:
        parser.error("custom cases must be explicitly marked --private")
    elif args.private and not args.cases:
        parser.error("--private requires an explicit cases source")
    if args.mode == "score" and not args.predictions:
        parser.error("score requires --predictions")
    if args.mode != "score" and args.predictions:
        parser.error("only score accepts --predictions")
    if args.mode != "integrity" and args.cases == "-":
        parser.error("streaming cases are supported only in private integrity mode")
    try:
        if args.cases == "-":
            output = integrity(sys.stdin)
        else:
            filename = Path(args.cases) if args.cases else PUBLIC_CASES
            with filename.open(encoding="utf-8") as source:
                if args.mode == "integrity":
                    output = integrity(source)
                else:
                    cases = load_cases(source)
                    if args.mode == "validate":
                        output = {"status": "valid", "cases": len(cases)}
                        if not args.private:
                            output["languages"] = dict(sorted(Counter(c["language"] for c in cases).items()))
                            output["phenomena"] = dict(sorted(Counter(c["phenomenon"] for c in cases).items()))
                    else:
                        with Path(args.predictions).open(encoding="utf-8") as pred_source:
                            preds = load_predictions(pred_source, {c["id"] for c in cases})
                        output = score(cases, preds, private=args.private)
        print(json.dumps(output, sort_keys=True, separators=(",", ":"), allow_nan=False))
        return 0
    except Exception as exc:
        # Private bank questions, labels, paths and source excerpts must never
        # leak through logs, exception tracebacks or accidental JSON output.
        print("private benchmark rejected input" if args.private else f"benchmark rejected input: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
