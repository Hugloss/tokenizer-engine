"""Shared experiment receipt format (G1).

Generalizes the EXP063/EXP064 receipt shapes into one envelope so new
experiments record the same provenance: protocol identity, code
commit, seeds, splits, compute budget, arm configurations, guard
metrics, evidence class and outcome status -- including negative,
blocked and underpowered outcomes, which are results, not failures to
hide. Legacy mock receipts (EXP063-mock-v2/v3/v4) remain recognizable
through ``recognize_legacy``; they are not rewritten.

Receipts are metadata. Publisher rows never belong in a receipt;
per-row predictions reference surface hashes where redistribution is
restricted.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import math
import json
import re

FORMAT = "tokenizer-experiment-receipt/1"
LEGACY_FORMATS = frozenset(("EXP063-mock-v2", "EXP063-mock-v3", "EXP063-mock-v4"))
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


def _validate_json(value, path: str, ancestors: set[int]) -> None:
    if type(value) in (dict, list):
        _check(id(value) not in ancestors, path, "circular reference")
        ancestors.add(id(value))
    if type(value) is dict:
        for key, child in value.items():
            _check(type(key) is str, path, "JSON object keys must be strings")
            _validate_json(key, path, ancestors)
            _validate_json(child, f"{path}.{key}", ancestors)
    elif type(value) is list:
        for index, item in enumerate(value):
            _validate_json(item, f"{path}[{index}]", ancestors)
    elif type(value) is int:
        try:
            str(value)  # Same decimal conversion limit as json.dumps.
        except ValueError:
            _fail(path, "integer exceeds the JSON encoder's digit limit")
    elif type(value) is float:
        _check(math.isfinite(value), path, "finite number required")
    elif type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            _fail(path, "invalid Unicode")
    elif value is not None and type(value) is not bool:
        _fail(path, "expected JSON value")
    if type(value) in (dict, list):
        ancestors.remove(id(value))


def validate_receipt(receipt: object) -> dict:
    """Validate one receipt envelope; returns it unchanged."""
    _check(type(receipt) is dict, "$", "receipt must be an object")
    try:
        _validate_json(receipt, "$", set())
    except RecursionError:
        _fail("$", "JSON nesting exceeds the interpreter's recursion limit")
    missing = _REQUIRED - set(receipt)
    _check(not missing, "$", f"missing fields {sorted(missing)}")
    _check(receipt["format"] == FORMAT, "$.format",
           f"expected {FORMAT!r}")
    _check(type(receipt["experiment"]) is str and receipt["experiment"].strip(),
           "$.experiment", "nonempty experiment id required")
    _check(type(receipt["status"]) is str and receipt["status"] in STATUSES, "$.status",
           f"status must be one of {sorted(STATUSES)}")
    _check(type(receipt["evidence_class"]) is str and receipt["evidence_class"] in EVIDENCE_CLASSES,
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
           and protocol["ref"].strip(), "$.protocol.ref",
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
    _check(type(code.get("python")) is str and code["python"].strip(),
           "$.code.python", "python version required")

    budget = receipt["budget"]
    _check(type(budget) is dict, "$.budget", "object required")
    for key in ("cores", "threads"):
        _check(type(budget.get(key)) is int and budget[key] >= 1,
               f"$.budget.{key}", "positive integer required")

    _check(type(receipt["arms"]) is dict and bool(receipt["arms"]),
           "$.arms", "at least one arm required; losing arms are kept")
    for name, arm in receipt["arms"].items():
        _check(name.strip() and type(arm) is dict, f"$.arms.{name}",
               "named arm object required")
    _check(type(receipt["guard_metrics"]) is dict,
           "$.guard_metrics", "object required")
    if not receipt["guard_metrics"]:
        _check(type(receipt.get("notes")) is str and receipt["notes"].strip(),
               "$.notes", "explain missing guard metrics")
    timestamp = receipt["created_utc"]
    _check(type(timestamp) is str and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?Z",
        timestamp), "$.created_utc", "UTC timestamp ending in Z required")
    try:
        datetime.fromisoformat(timestamp)
    except ValueError:
        _fail("$.created_utc", "invalid UTC timestamp")

    data = receipt.get("data")
    if data is not None:
        _check(type(data) is dict, "$.data", "object required")
        if receipt["evidence_class"] == "gold":
            _check(type(data.get("source_id")) is str and data["source_id"].strip(),
                   "$.data.source_id", "gold receipts name their source")
            _check(type(data.get("sha256")) is str
                   and _SHA256.fullmatch(data["sha256"]) is not None,
                   "$.data.sha256", "gold receipts pin original SHA-256")
    elif receipt["evidence_class"] == "gold":
        _fail("$.data", "gold receipts require a data block")
    return receipt


def recognize_legacy(receipt: object) -> str | None:
    """Name a legacy receipt format, or None if not recognized."""
    if (type(receipt) is dict and type(receipt.get("format")) is str
            and receipt["format"] in LEGACY_FORMATS):
        return receipt["format"]
    return None


def canonical_dumps(receipt: dict) -> str:
    """Canonical JSON for hashing/archival; validates first."""
    validate_receipt(receipt)
    return json.dumps(receipt, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def receipt_sha256(receipt: dict) -> str:
    return hashlib.sha256(canonical_dumps(receipt).encode("utf-8")).hexdigest()
