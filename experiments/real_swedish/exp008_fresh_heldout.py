"""EXP068 confirmation. See AMENDMENT_068.md for input and exposure requirements."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "compound_allomorphs"), str(HERE.parents[1] / "src")]

from exp008_baselines import build_dp_lexicon, dp_segment, evaluate
from exp008_supervised import fit, predict, select_threshold
from exp063_runner import normalize
from preflight import AuditedWord, paired_bootstrap_delta

FRESH_SALT = "EXP068-fresh-v1|"


def fresh_split(surface: str) -> str:
    digest = hashlib.sha256((FRESH_SALT + surface).encode()).digest()
    bucket = 100 * int.from_bytes(digest, "big") // (1 << 256)
    return "train" if bucket < 65 else "validation" if bucket < 80 else "test"


def partition(rows, exposed):
    parts = {"train": [], "validation": [], "test": []}
    seen = set()
    for row in rows:
        surface = row["surface"]
        if not surface or not unicodedata.is_normalized("NFC", surface) or surface in seen:
            raise ValueError("review duplicates and NFC variants before confirmation")
        seen.add(surface)
        group = fresh_split(surface)
        if group != "train" and surface in exposed:
            raise ValueError("previously exposed held-out surface")
        parts[group].append(row)
    for group, part in parts.items():
        if not any(r["cohort"] == "compound" and r["boundaries"] for r in part):
            raise ValueError(f"no scored compounds in {group}")
    return parts


def _score(parts):
    train, validation, test = (parts[k] for k in ("train", "validation", "test"))
    vectorizer, clf = fit(train)
    threshold, _ = select_threshold(vectorizer, clf, validation)
    lexicon = build_dp_lexicon(train)
    supervised = {r["surface"]: predict(r["surface"], vectorizer, clf, threshold) for r in test}
    dp = {r["surface"]: dp_segment(r["surface"], lexicon) for r in test}
    paired_rows = tuple(AuditedWord(r["surface"], r["surface"], tuple(r["lexemes"]),
                                   tuple(r["boundaries"]), r["cohort"], (r["surface"],))
                        for r in test)
    ci = paired_bootstrap_delta(paired_rows, supervised, dp)
    return {
        "salt": FRESH_SALT, "threshold": threshold,
        "cohorts": {name: len(part) for name, part in parts.items()},
        "supervised_v1": evaluate(supervised.__getitem__, test),
        "char_lexicon_dp": evaluate(dp.__getitem__, test),
        "whole_word": evaluate(lambda w: (), test),
        "paired_vs_dp": ci,
        "metric_gate_passed": ci["delta_macro_f1"] > 0 and ci["ci95_low"] > 0,
    }


def run(rows, *, exposed):
    """In-memory comparison for reviewed rows or authored fixtures."""
    return _score(partition(rows, exposed))


def _verified(path, digest):
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("missing reviewed SHA-256")
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("reviewed SHA-256 mismatch")
    return raw


def _object(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate JSON field")
    return dict(pairs)


def admitted(args):
    record = json.loads(_verified(args.permission_record, args.permission_sha256),
                        object_pairs_hook=_object)
    if (not isinstance(record, dict) or record.get("scope") != "EXP068"
            or record.get("approved") is not True
            or not all(isinstance(record.get(k), str) and record[k].strip()
                       for k in ("approver", "date", "source_id"))):
        raise ValueError("separate EXP068 approval required")
    if date.fromisoformat(record["date"]) > date.today():
        raise ValueError("future approval")
    receipt = json.loads(_verified(args.receipt, record.get("receipt_sha256")),
                         object_pairs_hook=_object)
    if (not isinstance(receipt, dict) or receipt.get("source_id") != record["source_id"]
            or receipt.get("sha256") != record.get("original_sha256")
            or type(receipt.get("bytes_verified")) is not int):
        raise ValueError("source receipt does not match approval")
    original = _verified(args.original, record.get("original_sha256"))
    if not original or len(original) != receipt["bytes_verified"]:
        raise ValueError("original length mismatch")
    history = json.loads(_verified(args.exposures, record.get("exposures_sha256")),
                         object_pairs_hook=_object)
    if (not isinstance(history, list) or not history
            or not all(isinstance(s, str) and s.strip() for s in history)):
        raise ValueError("prior exposure inventory required")
    exposed = {unicodedata.normalize("NFC", s) for s in history}
    raw = _verified(args.input, record.get("input_sha256"))
    rows = (normalize(json.loads(line, object_pairs_hook=_object))
            for line in raw.decode("utf-8").splitlines() if line.strip())
    return partition(rows, exposed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input", "out", "original", "receipt", "exposures",
                 "permission-record", "permission-sha256"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    parts = admitted(args)
    # Reserve the output before fitting. Keep interrupted attempts visible.
    with open(args.out, "x", encoding="utf-8") as handle:
        results = _score(parts)
        results["approval_digest"] = args.permission_sha256
        json.dump(results, handle, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
