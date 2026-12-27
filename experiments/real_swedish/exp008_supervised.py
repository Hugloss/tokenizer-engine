"""EXP008 supervised boundary arm (see AMENDMENT_008_SUPERVISED.md).

EXP007-style per-gap logistic classifier trained on train-bucket
gold boundaries only; threshold selected on the validation
bucket; one test evaluation per cohort. No teacher inputs.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp008_baselines import cohort_rows, evaluate  # noqa: E402

THRESHOLDS = (0.3, 0.4, 0.5, 0.6, 0.7)
MAX_CUTS = 3  # 1-4 segment-count API constraint


def gap_features(word: str):
    result = []
    for i in range(1, len(word)):
        left, right = word[:i], word[i:]
        f = {f"L{k}": left[-k:] for k in (1, 2, 3)}
        f.update({f"R{k}": right[:k] for k in (1, 2, 3)})
        f["cross1"] = left[-1:] + "|" + right[:1]
        f["cross2"] = left[-2:] + "|" + right[:2]
        result.append(f)
    return result


def training_data(rows, shuffled=False, seed=11):
    features, labels = [], []
    rng = np.random.default_rng(seed)
    for row in rows:
        y = np.array([int(i in set(row["boundaries"]))
                      for i in range(1, len(row["surface"]))], dtype=np.int64)
        if shuffled:
            y = rng.permutation(y)
        features.extend(gap_features(row["surface"]))
        labels.extend(y.tolist())
    return features, np.array(labels, dtype=np.int64)


def fit(rows, shuffled=False):
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression
    features, labels = training_data(rows, shuffled)
    vectorizer = DictVectorizer()
    x = vectorizer.fit_transform(features)
    clf = LogisticRegression(max_iter=1000, alpha=1.0,
                             class_weight="balanced", random_state=0)
    clf.fit(x, labels)
    return vectorizer, clf


def predict(word, vectorizer, clf, threshold):
    if len(word) < 2:
        return ()
    probabilities = clf.predict_proba(
        vectorizer.transform(gap_features(word)))[:, 1]
    chosen = [i + 1 for i, value in enumerate(probabilities)
              if value >= threshold]
    if len(chosen) > MAX_CUTS:
        chosen = sorted(chosen, key=lambda g: (-probabilities[g - 1], g))
        chosen = sorted(chosen[:MAX_CUTS])
    return tuple(chosen)


def _validation_rows(rows, kind):
    if kind == "recombination":
        return [r for r in rows if r["split"] == "validation"]
    from preflight import family_bucket
    return [r for r in rows
            if len({family_bucket(lex) for lex in r["lexemes"]}) == 1
            and next(iter({family_bucket(lex)
                           for lex in r["lexemes"]})) == "validation"]


def select_threshold(vectorizer, clf, validation_rows):
    best = None
    for threshold in THRESHOLDS:
        metrics = evaluate(
            lambda w: predict(w, vectorizer, clf, threshold),
            validation_rows)
        key = (metrics["macro_boundary_f1"] or 0.0, -abs(threshold - 0.5))
        if best is None or key > best[0]:
            best = (key, threshold, metrics)
    return best[1], best[2]


def run(rows):
    results = {}
    for kind in ("recombination", "root_disjoint"):
        train, test = cohort_rows(rows, kind)
        validation = _validation_rows(rows, kind)
        arms = {}
        for name, shuffled in (("supervised", False),
                               ("supervised_shuffled", True)):
            vectorizer, clf = fit(train, shuffled=shuffled)
            threshold, val_metrics = select_threshold(vectorizer, clf,
                                                      validation)
            arms[name] = {
                "threshold": threshold,
                "validation": val_metrics,
                "test": evaluate(
                    lambda w, v=vectorizer, c=clf, t=threshold:
                    predict(w, v, c, t), test),
            }
        results[kind] = arms
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="gold JSONL")
    parser.add_argument("--out", required=True, help="aggregate JSON")
    args = parser.parse_args(argv)
    from exp063_runner import prepare
    raw = [json.loads(line) for line in open(args.input, encoding="utf-8")
           if line.strip()]
    train, eligible, _inventory = prepare(raw)
    results = run(train + eligible)
    with open(args.out, "x", encoding="utf-8") as handle:
        json.dump(results, handle, indent=1, ensure_ascii=False)
    print(json.dumps(results, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
