"""Private SAOL citation-form/POS projection; no inflection/definition use.

The caller supplies separately approved original bytes and the acquisition
owner's pinned private receipt. Matching metadata is not independent rights
or gold attestation. No network, training, or lexical-record export.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
import json
from types import MappingProxyType

from .morphology_source_preflight import _norm

_MAX_BYTES = 64 * 1024 * 1024
_POS = {"NOUN": "noun", "VERB": "verb", "ADJ": "adjective", "ADV": "adverb"}
_SCOPE = "C7/C8 local private noncommercial citation lexicon; aggregates only"


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _constant(_):
    raise ValueError("nonfinite JSON value")


def _json(raw):
    failed = False
    try:
        result = json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                            parse_constant=_constant)
    except (ValueError, RecursionError):
        failed = True
    if failed or type(result) is not dict:
        raise ValueError("invalid bounded citation JSON")
    return result


@dataclass(frozen=True)
class CitationLexicon:
    entries: MappingProxyType = field(repr=False)
    _report_json: str = field(repr=False)

    def report(self):
        return json.loads(self._report_json)


def project_citation_lexicon(raw, *, receipt_bytes, receipt_sha256):
    if (type(receipt_bytes) is not bytes or not 0 < len(receipt_bytes) <= 128 * 1024
            or type(receipt_sha256) is not str
            or sha256(receipt_bytes).hexdigest() != receipt_sha256):
        raise ValueError("pinned private acquisition receipt required")
    receipt = _json(receipt_bytes)
    if (receipt.get("record_type") != "CALLER_PINNED_BYTES_ONLY"
            or type(receipt.get("schema_version")) is not int
            or receipt["schema_version"] != 1
            or receipt.get("source_id") != "TOK-D091"
            or receipt.get("original_filename") != "saol14-faksimil.jsonl"
            or receipt.get("operator_use_scope") != _SCOPE
            or type(receipt.get("permission_evidence_ref")) is not str
            or not receipt["permission_evidence_ref"].strip()
            or any(receipt.get(k) is not False for k in (
                "bytes_in_git", "training_authorized", "rights_independently_authenticated",
                "catalog_independently_attested", "point_in_time_verified"))):
        raise ValueError("citation-only acquisition receipt required")
    if (type(raw) is not bytes or not 0 < len(raw) <= _MAX_BYTES
            or type(receipt.get("bytes_verified")) is not int
            or receipt["bytes_verified"] != len(raw)
            or type(receipt.get("sha256")) is not str
            or sha256(raw).hexdigest() != receipt["sha256"]):
        raise ValueError("citation original differs from receipt")
    groups = defaultdict(set)
    counts = Counter()
    physical = Counter()
    for line in raw.splitlines():
        if not 0 < len(line) <= 1024 * 1024:
            raise ValueError("invalid citation JSONL record size")
        row = _json(line)
        word, pos = row.get("normaliserat_ord"), row.get("upos")
        if type(word) is not str or type(pos) is not str or not pos:
            raise ValueError("citation/POS schema differs")
        counts["physical_rows"] += 1
        # The analyzer accepts exact single words; no case-folded or NFC
        # substitution. Aliases are excluded instead of silently conflated.
        if (not word or len(word) > 128 or not word.isprintable()
                or any(c.isspace() for c in word)):
            counts["invalid_form_rows"] += 1
            continue
        key = _norm(word)
        groups[key].add((word, pos))
        physical[key] += 1
    entries = {}
    for key, readings in groups.items():
        words = {word for word, _ in readings}
        poses = {pos for _, pos in readings}
        if len(words) != 1:
            disposition = "alias"
        elif len(poses) != 1:
            disposition = "pos_conflict"
        elif next(iter(poses)) not in _POS:
            disposition = "unsupported_pos"
        else:
            word, pos = next(iter(readings))
            entries[word] = _POS[pos]
            disposition = "selected"
        counts[disposition + "_groups"] += 1
        counts[disposition + "_rows"] += physical[key]
    if not entries:
        raise ValueError("empty eligible citation lexicon")
    for disposition in ("alias", "pos_conflict", "unsupported_pos", "selected"):
        for suffix in ("_rows", "_groups"):
            counts.setdefault(disposition + suffix, 0)
    counts.setdefault("invalid_form_rows", 0)
    report = {"evidence_class": "citation-lexicon-projection-v1",
              "original_sha256": receipt["sha256"], "receipt_sha256": receipt_sha256,
              "counts": dict(counts), "selected_pos": dict(Counter(entries.values())),
              "pos_same_form_duplicates_not_distinct_lexemes": True,
              "gold_admitted": False, "training_authorized": False}
    return CitationLexicon(MappingProxyType(entries), json.dumps(report, sort_keys=True))
