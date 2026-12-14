"""Frozen, entirely authored SNI/spare-parts vocabulary stress benchmark.

This evaluates a small word-overlap retrieval diagnostic, NOT the private
classification-engine SNI or spare-parts classifiers, semantic understanding,
or real held-out publisher data. Source identity and train/validation are fixed.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path

from tokenizer_engine.word_commonness import (
    fit_word_commonness, prepare_words, prepared_lexical_overlap,
)

ROOT = Path(__file__).parent
DOMAINS = {"sni_activity": True, "spare_parts": False}  # casefold policy


def load() -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    files = (ROOT / "train.jsonl", ROOT / "validation.jsonl")
    groups: set[str] = set()
    identifiers: set[str] = set()
    seen_text: set[tuple[str, str]] = set()
    splits = []
    for i, file in enumerate(files):
        rows = []
        for line in file.read_text(encoding="utf-8").splitlines():
            value = json.loads(line)
            fields = ("id", "domain", "label", "text", "group")
            required = set(fields) | ({"phenomenon"} if i == 1 else set())
            if type(value) is not dict or set(value) != required or value["domain"] not in DOMAINS:
                raise ValueError("bad authored benchmark schema")
            for k in ("id", "group", "text"):
                if type(value[k]) is not str or not value[k] or len(value[k]) > 200:
                    raise ValueError("invalid authored entry")
            if value["label"] is not None and (type(value["label"]) is not str
                                                    or not value["label"]):
                raise ValueError("invalid benchmark label")
            if i == 0 and value["label"] is None:
                raise ValueError("train needs a label")
            if i == 1 and (type(value["phenomenon"]) is not str or not value["phenomenon"]):
                raise ValueError("validation needs a phenomenon")
            key = (value["domain"], value["text"].casefold())
            if value["id"] in identifiers or value["group"] in groups or key in seen_text:
                raise ValueError("duplicate or overlapping benchmark cohort")
            identifiers.add(value["id"])
            groups.add(value["group"])
            seen_text.add(key)
            rows.append(value)
        splits.append(tuple(rows))
    train, validation = splits
    for domain in DOMAINS:
        labels = {row["label"] for row in train if row["domain"] == domain}
        if len(labels) < 3 or not any(row["domain"] == domain for row in validation):
            raise ValueError("missing training support")
        if any(row["domain"] == domain and row["label"] is not None
               and row["label"] not in labels for row in validation):
            raise ValueError("validation label not supported by train")
    return train, validation


def _predict(query, prepared_train: tuple[tuple[str, object], ...], profile,
             weighting: str) -> str | None:
    by_label: dict[str, float] = {}
    for label, candidate in prepared_train:
        score = prepared_lexical_overlap(query, candidate, profile, weighting=weighting)
        by_label[label] = max(score, by_label.get(label, 0.0))
    ranked = sorted(by_label.items(), key=lambda pair: (-pair[1], pair[0]))
    if not ranked or ranked[0][1] <= 0 or (
            len(ranked) > 1 and ranked[0][1] - ranked[1][1] <= 1e-12):
        return None
    return ranked[0][0]


def evaluate(train: tuple[dict, ...], validation: tuple[dict, ...]) -> dict:
    out: dict[str, dict] = {}
    for domain, fold_case in DOMAINS.items():
        fit_rows = tuple(x for x in train if x["domain"] == domain)
        held_rows = tuple(x for x in validation if x["domain"] == domain)
        # Only the TRAIN text is available at profile fitting time.
        profile = fit_word_commonness((row["text"] for row in fit_rows), fold_case=fold_case)
        prepared_train = tuple((row["label"], prepare_words(row["text"], profile))
                               for row in fit_rows)
        prepared_validation = {row["id"]: prepare_words(row["text"], profile)
                               for row in held_rows}
        reported = {"train_n": len(fit_rows), "validation_n": len(held_rows),
                    "casefold": fold_case, "common_n": len(profile.common())}
        for mode in ("uniform", "idf"):
            predicted = {row["id"]: _predict(prepared_validation[row["id"]],
                                              prepared_train, profile, mode)
                         for row in held_rows}
            answerable = [r for r in held_rows if r["label"] is not None]
            abstain = [r for r in held_rows if r["label"] is None]
            labels = sorted({r["label"] for r in answerable})
            per_label = [sum(predicted[r["id"]] == label for r in answerable
                             if r["label"] == label) /
                         sum(r["label"] == label for r in answerable)
                         for label in labels]
            failures = defaultdict(int)
            for row in held_rows:
                if predicted[row["id"]] != row["label"]:
                    failures[row["phenomenon"]] += 1
            reported[mode] = {
                "correct": sum(predicted[r["id"]] == r["label"] for r in held_rows),
                "exact_accuracy": sum(predicted[r["id"]] == r["label"] for r in held_rows) / len(held_rows),
                "clear_top1": sum(predicted[r["id"]] == r["label"] for r in answerable) / len(answerable),
                "macro_top1": sum(per_label) / len(per_label),
                "clear_coverage": sum(predicted[r["id"]] is not None for r in answerable) / len(answerable),
                "abstention_accuracy": sum(predicted[r["id"]] is None for r in abstain) / len(abstain),
                "failures_by_phenomenon": dict(sorted(failures.items())),
            }
        out[domain] = reported
    return {"status": "synthetic_only", "domains": out}


if __name__ == "__main__":
    print(json.dumps(evaluate(*load()), sort_keys=True, ensure_ascii=False))
