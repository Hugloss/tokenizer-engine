"""Shared experiment receipt format (G1).

Generalizes the EXP063/EXP064 receipt shapes into one envelope so new
experiments record the same provenance: protocol identity, code
commit, seeds, splits, compute budget, arm configurations, guard
metrics, evidence class and outcome status -- including negative,
blocked and underpowered outcomes, which are results, not failures to
hide. Legacy receipts (EXP063-mock-v2, EXP064 summary) remain readable
through ``recognize_legacy``; they are not rewritten.

Receipts are metadata. Publisher rows never belong in a receipt;
per-row predictions reference surface hashes where redistribution is
restricted.
"""
from __future__ import annotations

import hashlib
import json
import re

FORMAT = "tokenizer-experiment-receipt/1"
LEGACY_FORMATS = frozenset(("EXP063-mock-v2",))
STATUSES = frozenset((
    "scored", "negative_result", "inconclusive", "blocked",
    "underpowered_not_scored", "failed",
))
EVIDENCE_CLASSES = frozenset(("authored", "synthetic", "gold", "downstream"))

_REQUIRED = frozenset((
    "format", "experiment", "status", "evidence_class",
    "promotion_eligible", "protocol", "code", "budget", "arms",
    "guard_metrics", "created_utc",
))
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{7,40}")


class ReceiptError(ValueError):
    """Receipt does not conform; message names the JSON path."""


def _fail(path: str, message: str) -> None:
    raise ReceiptError(f"{path}: {message}")


def _check(condition: bool, path: str, message: str) -> None:
    if not condition:
        _fail(path, message)


def validate_receipt(receipt: object) -> dict:
    """Validate one receipt envelope; returns it unchanged."""
    _check(type(receipt) is dict, "$", "receipt must be an object")
    missing = _REQUIRED - set(receipt)
    _check(not missing, "$", f"missing fields {sorted(missing)}")
    _check(receipt["format"] == FORMAT, "$.format",
           f"expected {FORMAT!r}")
    _check(type(receipt["experiment"]) is str and receipt["experiment"],
           "$.experiment", "nonempty experiment id required")
    _check(receipt["status"] in STATUSES, "$.status",
           f"status must be one of {sorted(STATUSES)}")
    _check(receipt["evidence_class"] in EVIDENCE_CLASSES,
           "$.evidence_class",
           f"evidence_class must be one of {sorted(EVIDENCE_CLASSES)}")
    _check(type(receipt["promotion_eligible"]) is bool,
           "$.promotion_eligible", "boolean required")
    if receipt["evidence_class"] in ("authored", "synthetic"):
        _check(receipt["promotion_eligible"] is False,
               "$.promotion_eligible",
               "authored/synthetic evidence cannot promote")
    if receipt["status"] != "scored":
        _check(receipt["promotion_eligible"] is False,
               "$.promotion_eligible",
               "only a scored receipt can be promotion-eligible")

    protocol = receipt["protocol"]
    _check(type(protocol) is dict and type(protocol.get("ref")) is str
           and protocol["ref"], "$.protocol.ref",
           "protocol reference required")
    if "sha256" in protocol:
        _check(type(protocol["sha256"]) is str
               and _SHA256.fullmatch(protocol["sha256"]) is not None,
               "$.protocol.sha256", "lowercase SHA-256 required")

    code = receipt["code"]
    _check(type(code) is dict, "$.code", "object required")
    _check(type(code.get("commit")) is str
           and _COMMIT.fullmatch(code["commit"]) is not None,
           "$.code.commit", "git commit id required")
    _check(type(code.get("python")) is str and code["python"],
           "$.code.python", "python version required")

    budget = receipt["budget"]
    _check(type(budget) is dict, "$.budget", "object required")
    for key in ("cores", "threads"):
        _check(type(budget.get(key)) is int and budget[key] >= 1,
               f"$.budget.{key}", "positive integer required")

    _check(type(receipt["arms"]) is dict and bool(receipt["arms"]),
           "$.arms", "at least one arm required; losing arms are kept")
    _check(type(receipt["guard_metrics"]) is dict,
           "$.guard_metrics", "object required (may be empty only "
           "with a recorded reason in notes)")
    _check(type(receipt["created_utc"]) is str
           and receipt["created_utc"].endswith("Z"),
           "$.created_utc", "UTC timestamp ending in Z required")

    data = receipt.get("data")
    if data is not None:
        _check(type(data) is dict, "$.data", "object required")
        if receipt["evidence_class"] == "gold":
            _check(type(data.get("source_id")) is str and data["source_id"],
                   "$.data.source_id", "gold receipts name their source")
            _check(type(data.get("sha256")) is str
                   and _SHA256.fullmatch(data["sha256"]) is not None,
                   "$.data.sha256", "gold receipts pin original SHA-256")
    elif receipt["evidence_class"] == "gold":
        _fail("$.data", "gold receipts require a data block")
    return receipt


def recognize_legacy(receipt: object) -> str | None:
    """Name a legacy receipt format, or None if not recognized."""
    if type(receipt) is dict and receipt.get("format") in LEGACY_FORMATS:
        return receipt["format"]
    return None


def canonical_dumps(receipt: dict) -> str:
    """Canonical JSON for hashing/archival; validates first."""
    validate_receipt(receipt)
    return json.dumps(receipt, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def receipt_sha256(receipt: dict) -> str:
    return hashlib.sha256(canonical_dumps(receipt).encode("utf-8")).hexdigest()
