"""EXP006: identifiability of interior signals in held-out compound minimal pairs.

Only synthetic pseudowords; no real-language or generative-tokenizer claims.
"""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import time

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from threadpoolctl import threadpool_limits

from fixture import COUNTS, CUES, SPLIT_SIZES, Row, make_splits

ARMS = ("ends", "all", "global", "char_tfidf", "all_shuffled")
ABLAT = ("oracle", "shift_one", "shift_cue")
N_CLASSES = len(CUES)
N_SLOTS = 4
N_BYTES = 256


def verify_fixture(splits: dict[str, list[Row]]) -> None:
    if {key: len(rows) for key, rows in splits.items()} != SPLIT_SIZES:
        raise ValueError("unexpected split sizes")
    seen_words: set[str] = set()
    seen_ids: set[str] = set()
    seen_contexts: dict[str, set[int]] = {}
    seen_target: dict[str, set[str]] = {}
    for split, rows in splits.items():
        seen_contexts[split] = {r.context for r in rows}
        seen_target[split] = {r.components[1] for r in rows}
        if Counter((r.label, len(r.components)) for r in rows) != {
                (label, count): len(rows) // (N_CLASSES * len(COUNTS))
                for label in range(N_CLASSES) for count in COUNTS}:
            raise ValueError("class/count imbalance")
        groups: dict[tuple[int, int], dict[int, Row]] = {}
        for row in rows:
            if row.text in seen_words or row.source_id in seen_ids:
                raise ValueError("duplicate or leaking word")
            seen_words.add(row.text)
            seen_ids.add(row.source_id)
            if row.text != "".join(row.components) or len(row.components) not in COUNTS:
                raise ValueError("bad component construction")
            if not row.components[1].startswith(CUES[row.label]):
                raise ValueError("class cue mismatch")
            groups.setdefault((row.context, len(row.components)), {})[row.label] = row
        if len(groups) != len(rows) // N_CLASSES:
            raise ValueError("missing minimal-pair group")
        for group in groups.values():
            if set(group) != set(range(N_CLASSES)):
                raise ValueError("missing class in minimal-pair group")
            ends = {(r.components[0], r.components[-1]) for r in group.values()}
            if len(ends) != 1:
                raise ValueError("endpoint component leaks labels")
            if len(next(iter(group.values())).components) == 4:
                if len({r.components[2] for r in group.values()}) != 1:
                    raise ValueError("neutral interior leaks label")
    keys = list(splits)
    for i, x in enumerate(keys):
        for y in keys[i + 1:]:
            if seen_contexts[x] & seen_contexts[y] or seen_target[x] & seen_target[y]:
                raise ValueError("context or target leaks across partitions")


def parts_at(row: Row, corruption: str) -> tuple[str, ...]:
    if corruption not in ABLAT:
        raise ValueError("unknown boundary ablation")
    if corruption == "oracle":
        return row.components
    left, target, *other = row.components
    shift = 1 if corruption == "shift_one" else len(CUES[row.label])
    if shift >= len(target):
        raise ValueError("cannot shift across entire component")
    # Offset is in codepoints, so an accented cue is not split mid-UTF-8 byte.
    shifted = (left + target[:shift], target[shift:], *other)
    assert "".join(shifted) == row.text
    return tuple(shifted)


def histogram_features(rows: list[Row], arm: str, corruption: str = "oracle") -> np.ndarray:
    if arm not in ("ends", "all", "global", "all_shuffled"):
        raise ValueError("histogram arm unsupported")
    if arm != "all" and arm != "all_shuffled" and corruption != "oracle":
        raise ValueError("boundary corruption only for all-component arms")
    x = np.zeros((len(rows), N_SLOTS, N_BYTES), dtype=np.float64)
    for idx, row in enumerate(rows):
        parts = parts_at(row, corruption)
        if arm == "global":
            slots = ((0, row.text),)
        elif arm == "ends":
            slots = ((0, parts[0]), (3, parts[-1]))
        else:
            slots = ((0, parts[0]), (1, parts[1]), (3, parts[-1]))
            if len(parts) == 4:
                slots += ((2, parts[2]),)
        for slot, component in slots:
            data = component.encode("utf-8")
            if not data:
                raise ValueError("empty component")
            x[idx, slot] = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=N_BYTES) / len(data)
    return x.reshape(len(rows), -1)


def wrong_training_labels(rows: list[Row]) -> np.ndarray:
    """Context-wise balanced label permutation, rotating once per context group."""
    return np.array([(row.label + row.context % N_CLASSES) % N_CLASSES for row in rows])


def score(rows: list[Row], probabilities: np.ndarray) -> dict:
    truth = np.array([r.label for r in rows])
    predictions = probabilities.argmax(axis=1)
    cells = {}
    for key, indices in (("all", np.arange(len(rows))), *(
            (str(k), np.array([i for i, r in enumerate(rows) if len(r.components) == k]))
            for k in COUNTS)):
        correct = int((predictions[indices] == truth[indices]).sum())
        cells[key] = {"n": len(indices), "correct": correct,
                      "accuracy": correct / len(indices),
                      "log_loss": float(log_loss(truth[indices], probabilities[indices], labels=list(range(N_CLASSES))))}
    return {"total": cells.pop("all"), "by_count": cells}


def fit_one(arm: str, splits: dict[str, list[Row]]) -> dict:
    train = splits["train"]
    clock = time.perf_counter()
    if arm == "char_tfidf":
        vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 5))
        x = vectorizer.fit_transform([r.text for r in train])
        transform = lambda rows, corruption="oracle": vectorizer.transform([r.text for r in rows])
        dimension = x.shape[1]
    else:
        x = histogram_features(train, arm)
        transform = lambda rows, corruption="oracle": histogram_features(rows, arm, corruption)
        dimension = x.shape[1]
    labels = wrong_training_labels(train) if arm == "all_shuffled" else [r.label for r in train]
    clf = LogisticRegression(max_iter=1000, C=10, random_state=0)
    clf.fit(x, labels)
    elapsed = time.perf_counter() - clock
    measures = {split: score(rows, clf.predict_proba(transform(rows))) for split, rows in splits.items()}
    if arm == "all":
        measures["test_shift_one"] = score(splits["test"], clf.predict_proba(transform(splits["test"], "shift_one")))
        measures["test_shift_cue"] = score(splits["test"], clf.predict_proba(transform(splits["test"], "shift_cue")))
    return {"arm": arm, "feature_dimension": dimension, "logistic_coefficients": int(clf.coef_.size + clf.intercept_.size),
            "converged": bool(max(clf.n_iter_) < 1000), "fit_seconds": elapsed,
            "training_labels_shuffled": arm == "all_shuffled", "metrics": measures}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if len(args.source_commit) != 40 or not all(c in "0123456789abcdef" for c in args.source_commit):
        parser.error("requires a frozen source commit SHA")
    if args.output.exists():
        parser.error("refusing to overwrite an existing receipt")
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 2:
        raise RuntimeError(f"requires exactly two CPU cores; got {affinity}")
    paths = (Path(__file__), Path(__file__).with_name("fixture.py"))
    fingerprints = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    splits = make_splits()
    verify_fixture(splits)
    fixture_hash = hashlib.sha256(json.dumps(
        {k: [asdict(r) for r in v] for k, v in splits.items()},
        sort_keys=True, ensure_ascii=False, separators=(",",", ":")).encode()).hexdigest()
    with threadpool_limits(limits=2):
        runs = [fit_one(arm, splits) for arm in ARMS]
    if fingerprints != {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}:
        raise RuntimeError("source changed while fitting")
    receipt = {"experiment": "006", "synthetic_only": True,
               "source_commit": args.source_commit, "source_sha256": fingerprints,
               "fixture_sha256": fixture_hash, "cpu_affinity": affinity,
               "blas_thread_limit": 2, "python": platform.python_version(),
               "numpy": np.__version__, "sklearn": sklearn.__version__,
               "sizes": {key: len(rows) for key, rows in splits.items()},
               "uniform_log_loss": math.log(N_CLASSES), "chance_accuracy": 1/N_CLASSES,
               "runs": runs}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({r["arm"]: {k: r["metrics"][k]["total"] for k in r["metrics"] if k.startswith("test")}
                      for r in runs}, indent=2))


if __name__ == "__main__":
    main()
