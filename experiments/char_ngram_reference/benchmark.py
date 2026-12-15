"""Frozen public CHARREF001: train-only character n-gram retrieval comparison.

This is a fixed authored synthetic diagnostic, not an SNI/parts classifier or
rights-approved independent holdout. No hyperparameter search is performed.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import fsum, log, sqrt
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2] / "benchmarks" / "domain_commonness"
EXPECTED_SHA256 = {
    "train.jsonl": "03cf3d1d0b69ef30989b92a1b83e29b05eab242a1e60977075608a67d2a8bc7f",
    "validation.jsonl": "14ce87ac85e7a4d63dac86b9e28e08c6653558d67dc57e046518a1471b269e1a",
}
DOMAIN_CASEFOLD = {"sni_activity": True, "spare_parts": False}
NGRAM_COUNTS = (3, 4, 5)


def load_fixed() -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    """Admit only the previously published exact input bytes and fixed splits."""
    splits = []
    seen_ids, seen_groups, seen_texts = set(), set(), set()
    for i, name in enumerate(("train.jsonl", "validation.jsonl")):
        raw = (ROOT / name).read_bytes()
        if sha256(raw).hexdigest() != EXPECTED_SHA256[name]:
            raise ValueError("frozen authored source identity differs")
        rows = tuple(json.loads(line) for line in raw.decode("utf-8").splitlines())
        for row in rows:
            required = {"id", "domain", "label", "text", "group"}
            if i:
                required.add("phenomenon")
            if (type(row) is not dict or set(row) != required
                    or row["domain"] not in DOMAIN_CASEFOLD
                    or type(row["id"]) is not str or not row["id"]
                    or type(row["group"]) is not str or not row["group"]
                    or type(row["text"]) is not str or not row["text"]
                    or type(row["label"]) not in (str, type(None))
                    or (i == 0 and not row["label"])):
                raise ValueError("invalid frozen authored corpus record")
            key = (row["domain"], row["text"].casefold())
            if (row["id"] in seen_ids or row["group"] in seen_groups
                    or key in seen_texts):
                raise ValueError("overlapping authored TRAIN/VALIDATION record")
            seen_ids.add(row["id"])
            seen_groups.add(row["group"])
            seen_texts.add(key)
        splits.append(rows)
    train, validation = splits
    if (len(train) != 16 or len(validation) != 24
            or any(sum(row["domain"] == domain for row in train) != 8
                   or sum(row["domain"] == domain for row in validation) != 12
                   for domain in DOMAIN_CASEFOLD)):
        raise ValueError("frozen domain cohort denominator changed")
    for domain in DOMAIN_CASEFOLD:
        known = {row["label"] for row in train if row["domain"] == domain}
        if any(row["label"] not in known | {None} for row in validation
               if row["domain"] == domain):
            raise ValueError("unknown authored validation label")
    return train, validation


def character_features(text: str, *, fold_case: bool) -> frozenset[str]:
    """Binary within-word char_wb-style n-grams, without token crossing."""
    if type(text) is not str or type(fold_case) is not bool:
        raise ValueError("original text and exact domain case policy required")
    text.encode("utf-8", "strict")
    grams = set()
    for item in re.findall(r"\w+", text, flags=re.UNICODE):
        word = item.casefold() if fold_case else item
        padded = " " + word + " "
        for size in NGRAM_COUNTS:
            grams.update(padded[j:j + size]
                         for j in range(len(padded) - size + 1))
    return frozenset(grams)


def _fitted(train: tuple[dict, ...], *, fold_case: bool):
    """One fixed TRAIN pass, one reusable weighted vector per exemplar."""
    prepared = tuple((row["label"], character_features(row["text"], fold_case=fold_case))
                     for row in train)
    n = len(prepared)
    if not n:
        raise ValueError("nonempty TRAIN is required")
    df = Counter(g for _, features in prepared for g in features)
    squared = {g: (1 + log((n + 1) / (count + 1))) ** 2 for g, count in df.items()}
    unseen = (1 + log(n + 1)) ** 2
    exemplars = tuple((label, features, fsum(squared[g] for g in sorted(features)))
                      for label, features in prepared)
    return squared, unseen, exemplars


def _predict(text: str, *, fold_case: bool, fitted) -> str | None:
    squared, unseen, exemplars = fitted
    query = character_features(text, fold_case=fold_case)
    qnorm = fsum(squared.get(g, unseen) for g in sorted(query))
    if qnorm <= 0:
        return None
    maxima: dict[str, float] = {}
    for label, grams, tnorm in exemplars:
        dot = fsum(squared[g] for g in sorted(grams & query))
        score = dot / sqrt(qnorm * tnorm) if tnorm else 0.0
        maxima[label] = max(score, maxima.get(label, 0.0))
    ranked = sorted(maxima.items(), key=lambda item: (-item[1], item[0]))
    if (not ranked or ranked[0][1] <= 0
            or (len(ranked) > 1 and ranked[0][1] - ranked[1][1] <= 1e-12)):
        return None
    return ranked[0][0]


def evaluate(train: tuple[dict, ...], validation: tuple[dict, ...]) -> dict:
    out = {}
    for domain, fold_case in DOMAIN_CASEFOLD.items():
        training = tuple(row for row in train if row["domain"] == domain)
        held = tuple(row for row in validation if row["domain"] == domain)
        fitted = _fitted(training, fold_case=fold_case)
        predicted = {row["id"]: _predict(row["text"], fold_case=fold_case,
                                         fitted=fitted) for row in held}
        clear = [row for row in held if row["label"] is not None]
        unknown = [row for row in held if row["label"] is None]
        labels = sorted({row["label"] for row in clear})
        per_label = [sum(predicted[row["id"]] == label for row in clear
                         if row["label"] == label) /
                     sum(row["label"] == label for row in clear) for label in labels]
        failures = defaultdict(int)
        for row in held:
            if predicted[row["id"]] != row["label"]:
                failures[row["phenomenon"]] += 1
        out[domain] = {
            "train_n": len(training),
            "validation_n": len(held),
            "correct": sum(predicted[row["id"]] == row["label"] for row in held),
            "clear_top1": sum(predicted[row["id"]] == row["label"] for row in clear) / len(clear),
            "macro_top1": fsum(per_label) / len(per_label),
            "clear_coverage": sum(predicted[row["id"]] is not None for row in clear) / len(clear),
            "abstention_accuracy": sum(predicted[row["id"]] is None for row in unknown) / len(unknown),
            "failures_by_phenomenon": dict(sorted(failures.items())),
        }
        out[domain]["exact_accuracy"] = out[domain]["correct"] / len(held)
    return {"status": "authored_synthetic_only", "method": "train_binary_charwb_3_5_idf_cosine_v1",
            "domains": out}


if __name__ == "__main__":
    print(json.dumps(evaluate(*load_fixed()), sort_keys=True, ensure_ascii=False))
