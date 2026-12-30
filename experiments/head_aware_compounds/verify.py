"""Source-free arithmetic/selection audit; not an independent gold rescore."""
from hashlib import sha256
import json
from pathlib import Path


def verify(result, prior):
    if any(result.get(k) is not False for k in (
            "heldouts_scored", "editorial_scored", "training_performed", "production_promoted")):
        raise ValueError("invalid scope")
    if result["reports"]["guarded_conservative"] != prior["reports"]["guarded_conservative"]:
        raise ValueError("historical comparator mismatch")
    order = ("guarded_conservative", "guarded_two_part", "head_aware_three_part",
             "head_aware_two_part", "head_aware_cautious")
    if set(result["reports"]) != set(order):
        raise ValueError("missing/extra arm")
    eligible = []
    ranks = {}
    for name in order:
        report = result["reports"][name]
        c, d = report["compound"], report["derivation_splits"]
        if (c["positive"], c["negative"], d["total"]) != (1108, 567, 1245):
            raise ValueError("cohort count mismatch")
        if (c["candidate_positive_exact"] != c["baseline_positive_exact"] + c["positive_gained"] - c["positive_lost"]
                or c["candidate_negative_exact"] != c["baseline_negative_exact"] + c["negative_gained"] - c["negative_lost"]
                or c["candidate_negative_exact"] + c["candidate_negative_recognized_split"] != 567
                or d["candidate"]["count"] != d["baseline"]["count"] + d["introduced"] - d["removed"]
                or report["c8"] != prior["reports"]["guarded_conservative"]["c8"]):
            raise ValueError("paired arithmetic mismatch or altered morphology analyzer")
        p, n, s = c["candidate_positive_exact"], c["candidate_negative_recognized_split"], d["candidate"]["count"]
        if p >= 381 and n <= 29 and s <= 33:
            eligible.append(name)
            ranks[name] = (p, -n, -s)
    if eligible != result["eligible"] or max(eligible, key=ranks.__getitem__) != result["selected"]:
        raise ValueError("selection mismatch")
    return {"aggregate_arithmetic": "pass", "historical_comparator": "pass",
            "selection": "pass", "independent_gold_rescore": False}


if __name__ == "__main__":
    root = Path(__file__).parent
    receipt = root / "development.aggregate.json"
    previous = root.parent / "compound_qualification_20261230" / "guarded_development.json"
    result = json.loads(receipt.read_bytes())
    if result["previous_development_sha256"] != sha256(previous.read_bytes()).hexdigest():
        raise ValueError("previous receipt identity mismatch")
    print(json.dumps(verify(result, json.loads(previous.read_bytes())), sort_keys=True))
