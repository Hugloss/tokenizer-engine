"""EXP008 fresh held-out confirmation (PROTOCOL_008_FRESH_HELDOUT.md).

Re-partitions admitted gold with a new salt so no fresh test row
informed earlier variant selection. Refuses to run without a
permission record; fixture tests need no gold.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp008_baselines import build_dp_lexicon, dp_segment, evaluate  # noqa: E402
from exp008_supervised import fit, predict, select_threshold  # noqa: E402

FRESH_SALT = "EXP068-fresh-v1|"


def fresh_split(surface: str) -> str:
    digest = hashlib.sha256((FRESH_SALT + surface).encode()).digest()
    bucket = 100 * int.from_bytes(digest, "big") // (1 << 256)
    return "train" if bucket < 65 else "validation" if bucket < 80 else "test"


def run(rows):
    for row in rows:
        row["fresh_split"] = fresh_split(row["surface"])
    train = [r for r in rows if r["fresh_split"] == "train"]
    validation = [r for r in rows if r["fresh_split"] == "validation"]
    test = [r for r in rows if r["fresh_split"] == "test"]
    vectorizer, clf = fit(train)
    threshold, _val = select_threshold(vectorizer, clf, validation)
    lexicon = build_dp_lexicon(train)
    return {
        "salt": FRESH_SALT, "threshold": threshold,
        "cohorts": {name: len(part) for name, part in
                    (("train", train), ("validation", validation),
                     ("test", test))},
        "supervised_v1": evaluate(
            lambda w: predict(w, vectorizer, clf, threshold), test),
        "char_lexicon_dp": evaluate(lambda w: dp_segment(w, lexicon),
                                    test),
        "whole_word": evaluate(lambda w: (), test),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="gold JSONL")
    parser.add_argument("--out", required=True, help="aggregate JSON")
    parser.add_argument("--permission-record", required=True,
                        help="file recording separate use permission")
    args = parser.parse_args(argv)
    if not os.path.isfile(args.permission_record):
        raise SystemExit(
            "fresh held-out confirmation requires a separate use "
            "permission record (CoDeRooMor approval is EXP063-only)")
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
