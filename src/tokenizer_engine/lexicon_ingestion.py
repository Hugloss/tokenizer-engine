"""Lexicon ingestion (D2): caller-supplied relation files -> RelationSet.

Accepts TSV (``source<TAB>target<TAB>kind[<TAB>context[<TAB>sense_id]]``)
or JSON (list of objects with the same fields). Every row is
validated through :class:`SemanticRelation`; exact duplicates are
deduplicated, while the same directed pair asserted with two
different kinds is a conflict and aborts ingestion. No network,
no external lexicon is embedded.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from .semantic_relations import RELATION_KINDS, RelationSet, SemanticRelation


@dataclass(frozen=True)
class IngestionReport:
    rows: int
    relations: int
    duplicates_removed: int
    by_kind: tuple[tuple[str, int], ...]


def _relation(source, target, kind, context=None, sense_id=None):
    if type(kind) is not str or kind not in RELATION_KINDS:
        raise ValueError(f"unknown semantic relation {kind!r}")
    return SemanticRelation(source, target, kind,
                            context=context,
                            sense_id=sense_id)


def _build(rows):
    seen: dict[tuple[str, str], str] = {}
    relations: dict[SemanticRelation, None] = {}
    duplicates = 0
    for source, target, kind, context, sense_id in rows:
        relation = _relation(source, target, kind, context, sense_id)
        key = (source, target)
        if key in seen and seen[key] != kind:
            raise ValueError(
                f"conflicting kinds for {source!r} -> {target!r}: "
                f"{seen[key]!r} vs {kind!r}")
        if relation in relations:
            duplicates += 1
            continue
        seen.setdefault(key, kind)
        relations[relation] = None
    by_kind: dict[str, int] = {}
    for relation in relations:
        by_kind[relation.kind] = by_kind.get(relation.kind, 0) + 1
    report = IngestionReport(len(rows), len(relations), duplicates,
                             tuple(sorted(by_kind.items())))
    return RelationSet(tuple(relations)), report


def ingest_tsv(text: str):
    """Parse TSV text; blank lines and ``#`` comments are skipped."""
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split("\t")
        if not 3 <= len(fields) <= 5:
            raise ValueError(f"expected 3-5 TSV fields, got {len(fields)}")
        fields += [""] * (5 - len(fields))
        rows.append((*fields[:3], fields[3] or None, fields[4] or None))
    return _build(rows)


def ingest_json(text: str):
    """Parse a JSON array of relation objects."""
    def unique_fields(pairs):
        record = dict(pairs)
        if len(record) != len(pairs):
            raise ValueError("duplicate lexicon field")
        return record

    data = json.loads(text, object_pairs_hook=unique_fields)
    if type(data) is not list:
        raise ValueError("lexicon JSON must be an array")
    rows = []
    for item in data:
        if type(item) is not dict:
            raise ValueError("lexicon entries must be objects")
        if set(item) - {"source", "target", "kind", "context", "sense_id"}:
            raise ValueError("unexpected lexicon field")
        rows.append((item.get("source"), item.get("target"),
                     item.get("kind"), item.get("context"),
                     item.get("sense_id")))
    return _build(rows)
