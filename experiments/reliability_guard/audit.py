"""Independent WSD004 raw-case audit; does not call the learned guard.

Regenerates each original fictional case from the pinned WSD002 fixture,
checks signal identities independently and recomputes all outcome summaries.
An immutable Git blob identity detects single-row tampering even if counts
and aggregate error rates would remain unchanged.
"""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

from experiments.learned_sense_gate.fixture import cases


ROOT = Path(__file__).resolve().parents[2]
RECEIPT = Path(__file__).with_name("receipt_WSD004.json")
EXPECTED_RECEIPT_BLOB = "701dca929c3490598c6b936bf7e9646287faf9eb"


def git_blob_sha(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def signal_digest(signals):
    # Independent from tokenizer_engine.reliability_guard.prepare_family_evidence
    manifest = [
        (s.sense_id, s.provider, s.family, float(s.strength), s.detail)
        for s in signals
    ]
    return hashlib.sha256(json.dumps(
        manifest, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False).encode("utf-8")).hexdigest()


def audit_data(receipt, *, check_source=True):
    require(receipt["kind"] == "WSD004_pseudoevidence_heldout", "receipt kind")
    require(receipt["tests_passed"] == 64, "focused test identity")
    require(receipt["python"].startswith("3.11."), "Python version")
    require(re.fullmatch(r"[a-f0-9]{40}", receipt["source_commit"]),
            "commit format")
    require(re.fullmatch(r"[a-f0-9]{40}", receipt["source_tree"]),
            "tree format")
    if check_source:
        for path, key in (
            ("src/tokenizer_engine/reliability_guard.py", "model_blob_sha"),
            ("experiments/reliability_guard/evaluate.py", "evaluation_blob_sha"),
            ("experiments/learned_sense_gate/fixture.py", "fixture_blob_sha"),
            ("experiments/reliability_guard/PROTOCOL_WSD004.md", "protocol_blob_sha"),
        ):
            require(git_blob_sha(ROOT / path) == receipt[key],
                    "source identity: " + path)
    experiment = receipt["cohorts"]
    require(experiment["train_count"] == 400 and
            experiment["validation_count"] == 150, "split sizes")
    require(experiment["model_senses"] == ["travel", "demolition"],
            "sense inventory")
    gate = experiment["original_gate"]
    require(gate["threshold"] == 0.7 and gate["min_families"] == 2 and
            gate["abstain_all"] is False and gate["validation_selected"] == 79 and
            gate["validation_unsafe"] == 10, "validation-only gate")
    require(experiment["reliability_policy"] == {
        "min_supporting": 2, "max_opposing": 0, "min_strength": 1.0,
        "min_margin": 0.25, "reject_unknown": True,
        "reject_conflicts": True, "positive_weight_only": True,
    }, "fixed predeclared policy")
    require(len(experiment["cpu_affinity"]) == 2 and
            len(set(experiment["cpu_affinity"])) == 2, "two CPU cores")
    require(len(experiment["heldout"]) == 2, "holdout number")
    all_ids = set()
    for cohort, split in zip(experiment["heldout"], ("test", "shift")):
        require(cohort["split"] == split, "holdout order")
        observed = cohort["observations"]
        originals = cases(split)
        require(len(observed) == len(originals) == 150 and
                cohort["count"] == 150, "case count")
        b_count = b_unsafe = g_count = g_unsafe = 0
        reasons = Counter()
        for row, original in zip(observed, originals):
            require(row["case_id"] == original.case_id and
                    row["case_id"] not in all_ids, "case identity/order")
            all_ids.add(row["case_id"])
            require(row["gold"] == original.gold, "gold identity")
            require(row["signal_sha256"] == signal_digest(original.signals),
                    "raw evidence identity")
            baseline, guarded = row["baseline_choice"], row["guarded_choice"]
            require(baseline in (None, "travel", "demolition"), "learned choice")
            require(guarded in (None, "travel", "demolition"), "guarded choice")
            require(type(row["confidence"]) in (int, float) and
                    math.isfinite(row["confidence"]) and
                    0.5 <= row["confidence"] <= 1.0, "confidence")
            reason = row["reason"]
            reasons[reason] += 1
            require(isinstance(row["supporting"], list) and
                    isinstance(row["opposing"], list) and
                    isinstance(row["conflicting"], list) and
                    isinstance(row["unknown"], list), "family diagnostics")
            if baseline is not None:
                b_count += 1
                b_unsafe += int(original.gold is None or original.gold != baseline)
            if reason == "accepted":
                require(baseline is not None and guarded == baseline and
                        len(row["supporting"]) >= 2 and
                        not row["opposing"] and not row["conflicting"] and
                        not row["unknown"], "unsafe accepted decision")
                g_count += 1
                g_unsafe += int(original.gold is None or original.gold != guarded)
            else:
                require(guarded is None, "veto fabricated selection")
                if baseline is None:
                    require(reason == "learned_abstention", "abstention identity")
                else:
                    require(reason in ("opposing_family", "family_conflict",
                                       "unknown_family", "insufficient_consensus"),
                            "unexplained veto")
        require(cohort["baseline_selected"] == b_count and
                cohort["baseline_unsafe"] == b_unsafe and
                cohort["guarded_selected"] == g_count and
                cohort["guarded_unsafe"] == g_unsafe, "aggregate counts")
        require(cohort["reasons"] == dict(sorted(reasons.items())),
                "reason histogram")
        for stem, count, unsafe in (("baseline", b_count, b_unsafe),
                                    ("guarded", g_count, g_unsafe)):
            require(math.isclose(cohort[stem + "_coverage"], count / 150,
                                 rel_tol=1e-14, abs_tol=0), "coverage")
            rate = unsafe / count if count else None
            if rate is None:
                require(cohort[stem + "_selected_error_rate"] is None,
                        "zero-coverage rate")
            else:
                require(math.isclose(cohort[stem + "_selected_error_rate"], rate,
                                     rel_tol=1e-14, abs_tol=0),
                        "selective error rate")
    require(len(all_ids) == 300, "disjoint held-out IDs")
    return True


def audit_receipt(path=RECEIPT):
    require(git_blob_sha(path) == EXPECTED_RECEIPT_BLOB, "receipt byte identity")
    return audit_data(json.loads(Path(path).read_text(encoding="utf-8")))


if __name__ == "__main__":
    assert audit_receipt()
    print("WSD004_AUDIT_OK=300 held-out source-pinned cases, no dropped errors")
