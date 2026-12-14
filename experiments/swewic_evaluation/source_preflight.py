"""SweWiC 2.0 schema-only source gate for caller-supplied original JSONL.

Publisher metadata (Bouma 2023) identifies the external format, not a byte
receipt. This module downloads nothing, commits no publisher sentences and
never uses publisher metadata as a model feature. It requires a caller-pinned
SHA256; production claims additionally require an independently observed
publisher ZIP/member checksum and reviewed rights provenance.
"""

from dataclasses import dataclass
import hashlib
import json
import math
import re
from types import MappingProxyType
from typing import Mapping
import unicodedata

from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


SPLITS = ("train", "dev", "test")
PUBLISHER_COUNTS = {"train": (4486, 2243), "dev": (500, 250),
                    "test": (1000, 500)}


@dataclass(frozen=True, slots=True)
class Focus:
    document: ContextDocument
    mention: TextSpan
    byte_start: int
    byte_stop: int
    router_compatible: bool


@dataclass(frozen=True, slots=True)
class WiCPair:
    case_id: str
    first: Focus
    second: Focus
    gold_same: bool

    @property
    def focus_key(self) -> tuple[str, str]:
        """Only exact observed surfaces, not inferred common lemma IDs."""
        return self.first.mention.surface, self.second.mention.surface


@dataclass(frozen=True, slots=True)
class ReadSplit:
    name: str
    source_sha256: str
    cases: tuple[WiCPair, ...]
    positive: int
    negative: int
    nonrouter_occurrences: int

    @property
    def size(self) -> int:
        return len(self.cases)


@dataclass(frozen=True, slots=True)
class DatasetAudit:
    source_sha256: Mapping[str, str]
    rows: Mapping[str, int]
    positives: Mapping[str, int]
    nonrouter_occurrences: Mapping[str, int]
    exact_focus_overlap: Mapping[str, int]
    exact_pair_overlap: Mapping[str, int]
    swapped_pair_overlap: Mapping[str, int]
    within_split_repeats: Mapping[str, int]
    conflicting_shared_labels: int
    overlap_case_ids: Mapping[str, tuple[tuple[str, str], ...]]
    clean_test_case_ids: tuple[str, ...]
    router_eligible_clean_test_case_ids: tuple[str, ...]
    unrestricted_test_qualified: bool
    # Original publisher ZIP and member paths are separate source provenance.
    level: str = "source_bytes_validated_with_leakage_diagnostics_no_model_accuracy"


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _reject_constant(token):
    raise ValueError("nonfinite JSON constant " + token)


def _finite_json_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON floating-point value")
    return value


def _utf8(value, name):
    if type(value) is not str:
        raise ValueError(name + " must be a plain string")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError(name + " contains invalid Unicode") from exc
    return value


def _focus(raw, side):
    if type(raw) is not dict:
        raise ValueError(side + " must be an object")
    context = _utf8(raw.get("context"), side + ".context")
    if not context:
        raise ValueError("empty context")
    # Publisher offsets refer to *NFKC-normalized* Unicode codepoints.
    # Do not silently normalize source text then reuse stale offsets.
    if not unicodedata.is_normalized("NFKC", context):
        raise ValueError("context not NFKC normalized: alignment needs review")
    word = raw.get("word")
    if type(word) is not dict:
        raise ValueError(side + ".word must be an object")
    surface = _utf8(word.get("text"), side + ".word.text")
    location = word.get("location")
    if type(location) is not dict:
        raise ValueError(side + ".word.location must be a nested object")
    start, stop = location.get("start"), location.get("stop")
    if (not surface or type(start) is not int or type(stop) is not int or
            not 0 <= start < stop <= len(context)):
        raise ValueError("invalid half-open Unicode focus bounds")
    if context[start:stop] != surface:
        raise ValueError("focus surface does not match exact context span")
    doc = ContextDocument.from_text(context)
    mention = TextSpan(start, stop, surface)
    index = doc.word_start_index.get(start)
    aligned = index is not None and doc.words[index] == mention
    return Focus(doc, mention, doc.byte_offsets[start], doc.byte_offsets[stop],
                 aligned)


def _sha(value):
    if type(value) is not str or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise ValueError("expected lowercase SHA256 digest")
    return value


def read_jsonl(data: bytes, *, split: str, expected_sha256: str,
               expected_count: int | None = None,
               max_bytes: int = 8_000_000, max_line_bytes: int = 128_000) -> ReadSplit:
    """Parse each literal JSONL record without exposing publisher metadata.

    Schema support is based on the publisher specification only; revalidate
    against real source bytes before claiming the source has been acquired.
    """
    if split not in SPLITS:
        raise ValueError("expected train/dev/test split")
    _sha(expected_sha256)
    if (type(data) is not bytes or type(max_bytes) is not int or
            max_bytes <= 0 or type(max_line_bytes) is not int or
            max_line_bytes <= 0 or len(data) > max_bytes):
        raise ValueError("invalid or oversized JSONL source")
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        raise ValueError("source bytes do not match declared SHA256")
    if type(expected_count) not in (int, type(None)) or (
            expected_count is not None and expected_count < 1):
        raise ValueError("invalid expected record count")
    result = []
    for i, line in enumerate(data.splitlines(), 1):
        if not line.strip() or len(line) > max_line_bytes:
            raise ValueError(f"{split}:{i} empty or oversized JSONL record")
        try:
            record = json.loads(line.decode("utf-8", "strict"),
                                object_pairs_hook=_strict_object,
                                parse_constant=_reject_constant,
                                parse_float=_finite_json_float)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"{split}:{i} invalid UTF-8/JSONL") from exc
        if (type(record) is not dict or
                record.get("label") not in ("same_sense", "different_sense") or
                type(record.get("label")) is not str):
            raise ValueError(f"{split}:{i} invalid published same/different label")
        # The observed source uses literal labels, *not* JSON booleans.
        # Neither the gold label nor the source 'meta' is exposed as
        # model-facing text/context evidence.
        try:
            first = _focus(record.get("first"), "first")
            second = _focus(record.get("second"), "second")
        except ValueError as exc:
            raise ValueError(f"{split}:{i} source focus: {exc}") from exc
        result.append(WiCPair(f"{split}:{i}", first, second,
                              record["label"] == "same_sense"))
    if not result:
        raise ValueError("empty source split")
    if expected_count is not None and len(result) != expected_count:
        raise ValueError("split record count does not match expected source")
    pos = sum(r.gold_same for r in result)
    return ReadSplit(split, expected_sha256, tuple(result), pos,
                     len(result)-pos,
                     sum(not focus.router_compatible for r in result
                         for focus in (r.first, r.second)))


def pair_identity(pair: WiCPair, *, symmetric: bool = True) -> str:
    """SHA256 identity of exact original contexts and focus spans.

    Binary same-sense is symmetric. The *symmetric* default canonicalizes
    first/second order so swapped contexts cannot evade leakage checks.
    It does not expose or normalize publisher sentences. Distinct from
    inferred common lemmas or lexical sense identities.
    """
    if not isinstance(pair, WiCPair) or type(symmetric) is not bool:
        raise ValueError("invalid source pair identity request")
    def item(focus):
        return (focus.document.text, focus.mention.start, focus.mention.end)
    entries = [item(pair.first), item(pair.second)]
    if symmetric:
        entries.sort()
    raw = json.dumps(entries, ensure_ascii=False,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def audit_splits(sources: Mapping[str, ReadSplit], *,
                 expected_counts: Mapping[str, tuple[int, int]] = PUBLISHER_COUNTS,
                 allow_known_overlap: bool = False) -> DatasetAudit:
    """Pin original split counts and expose all exact overlap information.

    Default fails closed on cross-cohort duplicate sentence pairs.
    `allow_known_overlap=True` is SOURCE DIAGNOSTICS ONLY and returns a
    visibly unqualified unrestricted test status where leakage is present.
    It must not be used to claim an unrestricted evaluation is leakage-free.
    """
    if type(allow_known_overlap) is not bool:
        raise ValueError("allow_known_overlap must be a plain boolean")
    if set(sources) != set(SPLITS) or set(expected_counts) != set(SPLITS):
        raise ValueError("require all three disjoint named publisher splits")
    for name in SPLITS:
        item = sources[name]
        if (not isinstance(item, ReadSplit) or item.name != name or
                (item.size, item.positive) != tuple(expected_counts[name]) or
                item.positive + item.negative != item.size):
            raise ValueError("unexpected source split size or label balance: " + name)
    # Once-derived source fingerprints can be reused by all later audits
    # without rescanning the original text or opening publisher files again.
    identities: dict[str, tuple[tuple[str, str, bool, str], ...]] = {}
    grouped: dict[str, dict[str, list[tuple[str, bool, str]]]] = {}
    surfaces: dict[str, set[str]] = {}
    for name in SPLITS:
        # Exactly ONE traversal of this split's parsed source cases.
        # All downstream metrics use these public/derived identities and
        # mappings, never rescan the original publisher files.
        records = []
        groups: dict[str, list[tuple[str, bool, str]]] = {}
        forms: set[str] = set()
        for item in sources[name].cases:
            canonical = pair_identity(item)
            ordered = pair_identity(item, symmetric=False)
            record = (canonical, ordered, item.gold_same, item.case_id)
            records.append(record)
            groups.setdefault(canonical, []).append(
                (ordered, item.gold_same, item.case_id))
            forms.add(item.first.mention.surface.casefold())
            forms.add(item.second.mention.surface.casefold())
        identities[name] = tuple(records)
        grouped[name] = groups
        surfaces[name] = forms
    by_split = {name: set(grouped[name]) for name in SPLITS}
    repeated = {name: len(identities[name]) - len(by_split[name])
                for name in SPLITS}
    overlap, swapped, overlap_case_ids = {}, {}, {}
    for a, b in (("train", "dev"), ("train", "test"), ("dev", "test")):
        shared = by_split[a] & by_split[b]
        key = a + "__" + b
        overlap[key] = len(shared)
        overlap_case_ids[key] = tuple(sorted(
            (left_id, right_id)
            for fp in shared
            for _, _, left_id in grouped[a][fp]
            for _, _, right_id in grouped[b][fp]
        ))
        swapped[key] = sum(
            not ({ordered for ordered, _, _ in grouped[a][fp]} &
                 {ordered for ordered, _, _ in grouped[b][fp]})
            for fp in shared
        )
    labels: dict[str, set[bool]] = {}
    for name in SPLITS:
        for fingerprint, rows in grouped[name].items():
            labels.setdefault(fingerprint, set()).update(
                label for _, label, _ in rows)
    conflicts = sum(len(values) > 1 for values in labels.values())
    excluded = by_split["train"] | by_split["dev"]
    original_test_ids = tuple(
        case_id for fingerprint, _, _, case_id in identities["test"]
        if fingerprint not in excluded
    )
    clean_ids = set(original_test_ids)
    router_test_ids = tuple(
        case.case_id for case in sources["test"].cases
        if case.case_id in clean_ids and
        case.first.router_compatible and case.second.router_compatible
    )
    if any(overlap.values()) and not allow_known_overlap:
        raise ValueError("exact sentence-pair reuse across splits: " +
                         ", ".join(key + "=" + str(value)
                                   for key, value in overlap.items() if value))
    focus_overlaps = {
        a + "__" + b: len(surfaces[a] & surfaces[b])
        for a, b in (("train", "dev"), ("train", "test"), ("dev", "test"))
    }
    # Don't confuse source-schema qualification with model correctness.
    # All public count inventories are immutable for downstream reuse.
    return DatasetAudit(
        source_sha256=MappingProxyType({k: sources[k].source_sha256 for k in SPLITS}),
        rows=MappingProxyType({k: sources[k].size for k in SPLITS}),
        positives=MappingProxyType({k: sources[k].positive for k in SPLITS}),
        nonrouter_occurrences=MappingProxyType({
            k: sources[k].nonrouter_occurrences for k in SPLITS}),
        exact_focus_overlap=MappingProxyType(focus_overlaps),
        exact_pair_overlap=MappingProxyType(overlap),
        swapped_pair_overlap=MappingProxyType(swapped),
        within_split_repeats=MappingProxyType(repeated),
        conflicting_shared_labels=conflicts,
        overlap_case_ids=MappingProxyType(overlap_case_ids),
        clean_test_case_ids=original_test_ids,
        router_eligible_clean_test_case_ids=router_test_ids,
        unrestricted_test_qualified=not any(overlap.values()) and not conflicts,
    )
