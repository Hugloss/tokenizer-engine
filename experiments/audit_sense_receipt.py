"""Recompute authored sense metrics without importing the scorer or any model."""
from collections import Counter, defaultdict
import math
import re

if __package__:
    from .receipt import receipt_sha256
else:
    from receipt import receipt_sha256


def require(ok):
    if not ok:
        raise ValueError("inconsistent authored sense evidence")


def _hash(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value)


def _same(actual, expected):
    require(type(actual) is type(expected))
    if isinstance(expected, dict):
        require(actual.keys() == expected.keys())
        for key in expected:
            _same(actual[key], expected[key])
    elif isinstance(expected, list):
        require(len(actual) == len(expected))
        for left, right in zip(actual, expected):
            _same(left, right)
    elif isinstance(expected, float):
        require(math.isclose(actual, expected, rel_tol=0, abs_tol=1e-12))
    else:
        require(actual == expected)


def audit(receipt, *, trusted_digest):
    """Verify a pinned receipt before comparing its recorded and reconstructed metrics."""
    try:
        _audit(receipt, trusted_digest)
    except (KeyError, AttributeError, IndexError, TypeError, OverflowError) as exc:
        raise ValueError("malformed sense evidence") from exc


def _audit(receipt, trusted_digest):
    """Check receipt integrity and arithmetic. No cohort freshness or rights claim."""
    require(receipt_sha256(receipt) == trusted_digest)
    require(receipt["experiment"] == "sense-id-v1" and receipt["status"] == "scored"
            and receipt["evidence_class"] == "authored" and receipt["promotion_eligible"] is False)
    _same(receipt["budget"], dict(cores=2, threads=2, seeds=[], fitting=False))
    require(receipt["protocol"]["ref"] == "docs/SENSE_ID_RECEIPT_V1.md")
    arm, data = receipt["arms"]["producer"], receipt["data"]
    require(arm["scoring"] == "exact-sense-id")
    require(all(_hash(v) for v in (receipt["protocol"]["sha256"], arm["config_sha256"],
                                   data["cohort_sha256"], data["inventory_sha256"])))
    inventory = data["inventory"]
    require(type(inventory) is dict and inventory)
    codes = set()
    for surface, ids in inventory.items():
        require(_hash(surface) and type(ids) is list)
        require(all(type(i) is int for i in ids) and sorted(set(ids)) == ids)
        codes.update(ids)
    require(codes == set(range(len(codes))))
    rows = arm["rows"]
    require(type(rows) is list and rows)
    spans, counts, correct, scores = set(), Counter(), Counter(), Counter()
    hits = Counter()
    freq, errors = defaultdict(Counter), defaultdict(Counter)
    pairs = scored = equal = predicted_equal = pair_hits = 0
    case, index, surface = -1, 0, None
    for r in rows:
        key, gold, pred, score = r["surface"], r["gold"], r["prediction"], r["score"]
        require(_hash(key) and _hash(r["span"]) and r["span"] not in spans)
        spans.add(r["span"])
        require(type(r["case"]) is int and type(r["index"]) is int)
        if r["case"] == case + 1:
            case, index, surface = case + 1, 0, key
        require(case >= 0 and (r["case"], r["index"], key) == (case, index, surface))
        ids = inventory.get(key, [])
        require(score is None or type(score) in (float, int) and math.isfinite(score))
        require(type(gold) is int and gold in ids)
        counts[gold] += 1
        freq[key][gold] += 1
        if pred is not None:
            require(type(pred) is int and pred in ids and type(score) in (float, int))
            scores[score] += 1
            if pred == gold:
                hits[score] += 1
                correct[gold] += 1
            else:
                errors[key][gold, pred] += 1
        if index % 2:
            pairs += 1
            equal += previous_gold == gold
            if pred is not None and previous_pred is not None:
                scored += 1
                predicted_equal += previous_pred == pred
                pair_hits += (previous_pred == pred) == (previous_gold == gold)
        previous_gold, previous_pred = gold, pred
        index += 1
    curve = []
    answered = right = 0
    n = len(rows)
    for threshold in sorted(scores, reverse=True):
        answered += scores[threshold]
        right += hits[threshold]
        curve.append(dict(threshold=float(threshold), coverage=answered/n, covered_accuracy=right/answered,
                          covered=answered, total=n, score_kind="heuristic_strength"))
    top = {}
    for surface, counter in freq.items():
        if len(counter) > 1:
            x, y = sorted(counter, key=lambda k: (-counter[k], k))[:2]
            top[surface] = {f"{x}/{y}": errors[surface][x, y], f"{y}/{x}": errors[surface][y, x]}
    z = 1.959964
    center = (right + z*z/2) / (n + z*z)
    margin = z * math.sqrt(right * (n-right)/n + z*z/4) / (n + z*z)
    _same(receipt["guard_metrics"], dict(abstentions=n-answered, inventory_checked=True))
    _same(arm["metrics"], dict(
        total=n, answered=answered, accuracy=right/n, coverage=answered/n,
        covered_accuracy=right/answered if answered else None,
        interval=[max(0.0, center-margin), min(1.0, center+margin)], curve=curve,
        per_sense={str(k): correct[k]/v for k, v in counts.items()}, top_pair=top,
        pairs=dict(total_pairs=pairs, scored_pairs=scored, correct=pair_hits,
                   accuracy=pair_hits/scored if scored else None, same_gold=equal,
                   same_predicted=predicted_equal) if pairs else None))
