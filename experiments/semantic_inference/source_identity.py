"""Content identity controls; not publisher authentication."""
import hashlib
import json
import unicodedata


def pair_digest(premise, hypothesis):
    if any(type(x) is not str or not x.strip() for x in (premise, hypothesis)):
        raise ValueError("nonempty sentence strings required")
    payload = json.dumps([unicodedata.normalize("NFC", x) for x in
                          (premise, hypothesis)], ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def audit_overlap(splits):
    """Count cross-split exact and reversed pairs, without changing labels.

    Caller supplies authorized split texts. Reversed pairs are contamination
    candidates, not equivalent directional inference examples.
    """
    seen = {}
    counts = {"exact": 0, "reversed": 0}
    for split, rows in splits.items():
        if split not in ("train", "dev", "test"):
            raise ValueError("unknown split")
        current = set()
        for premise, hypothesis in rows:
            forward = pair_digest(premise, hypothesis)
            reverse = pair_digest(hypothesis, premise)
            if forward in current:
                continue
            current.add(forward)
            for prior in seen.values():
                counts["exact"] += int(forward in prior)
                counts["reversed"] += int(reverse != forward and reverse in prior)
        seen[split] = current
    return counts
