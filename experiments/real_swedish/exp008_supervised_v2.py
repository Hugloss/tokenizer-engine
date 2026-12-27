"""EXP008 supervised arm v2 (see AMENDMENT_008_SUPERVISED_V2.md).

Feature variants V2/V3 built on the v1 per-gap logistic
classifier; variant selected on the validation bucket, then one
test evaluation. Train-lexicon evidence is train-bucket only.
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

from exp008_baselines import build_dp_lexicon, cohort_rows, evaluate  # noqa: E402
from exp008_supervised import (_validation_rows, gap_features, predict,  # noqa: E402
                               select_threshold)
from sklearn.feature_extraction import DictVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402


def _ngrams(text, sizes=(3, 4, 5)):
    return [text[i:i + k] for k in sizes for i in range(len(text) - k + 1)]


def _longest_match(text, lexicon_set, max_len, from_end):
    for k in range(min(len(text), max_len), 1, -1):
        probe = text[-k:] if from_end else text[:k]
        if probe in lexicon_set:
            return k
    return 0


def _lexicon_matches(word, gap, lexicon):
    """(left_len, right_len) of longest lexicon entries touching the gap."""
    if not lexicon:
        return 0, 0
    lexicon_set, max_len = lexicon
    return (_longest_match(word[:gap], lexicon_set, max_len, True),
            _longest_match(word[gap:], lexicon_set, max_len, False))


def v2_features(word, lexicon=None):
    result = []
    for i in range(1, len(word)):
        left, right = word[:i], word[i:]
        f = gap_features(word)[i - 1]
        for prefix, side in (("LNG", left[-4:]), ("RNG", right[:4])):
            for gram in _ngrams(side):
                f[f"{prefix}_{gram}"] = "1"
        if lexicon is not None:
            left_len, right_len = _lexicon_matches(word, i, lexicon)
            f["lex_left_len"] = str(left_len)
            f["lex_right_len"] = str(right_len)
            f["lex_left_known"] = str(bool(left_len))
            f["lex_right_known"] = str(bool(right_len))
        result.append(f)
    return result


def fit_v2(train_rows, lexicon=None, C=1.0):
    if lexicon is not None:
        lexicon = (set(lexicon), max(len(e) for e in lexicon))
    features, labels = [], []
    for row in train_rows:
        y = np.array([int(i in set(row["boundaries"]))
                      for i in range(1, len(row["surface"]))], dtype=np.int64)
        features.extend(v2_features(row["surface"], lexicon))
        labels.extend(y.tolist())
    vectorizer = DictVectorizer()
    x = vectorizer.fit_transform(features)
    # The research extra also supports releases predating alpha.
    regularization = ({"alpha": 1.0 / C} if "alpha" in LogisticRegression().get_params()
                      else {"C": C})
    clf = LogisticRegression(max_iter=1000, class_weight="balanced",
                             random_state=0, **regularization)
    clf.fit(x, np.array(labels, dtype=np.int64))
    return vectorizer, clf


def run(rows):
    results = {}
    for kind in ("recombination", "root_disjoint"):
        train, test = cohort_rows(rows, kind)
        validation = _validation_rows(rows, kind)
        lexicon = build_dp_lexicon(train)
        variants = {
            "V2": fit_v2(train, lexicon=None),
            "V3": fit_v2(train, lexicon=lexicon),
            "V3_C0.5": fit_v2(train, lexicon=lexicon, C=0.5),
            "V3_C2": fit_v2(train, lexicon=lexicon, C=2.0),
        }
        scored = {}
        for name, (vectorizer, clf) in variants.items():
            threshold, val_metrics = select_threshold(vectorizer, clf,
                                                      validation)
            scored[name] = (threshold, val_metrics)
        # Ties -> simpler variant, then C closest to 1.
        order = {"V2": 0, "V3": 1, "V3_C0.5": 2, "V3_C2": 2}
        best_name = max(
            scored,
            key=lambda n: (scored[n][1]["macro_boundary_f1"] or 0.0,
                           -order[n], -abs(
                               float(n.split("_C")[1]) - 1.0)
                           if "_C" in n else 0.0))
        vectorizer, clf = variants[best_name]
        threshold, val_metrics = scored[best_name]
        results[kind] = {
            "selected": best_name, "threshold": threshold,
            "validation": {n: m for n, (_, m) in scored.items()},
            "test": evaluate(
                lambda w: predict(w, vectorizer, clf, threshold), test),
        }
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
