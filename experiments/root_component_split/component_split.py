"""EXP050: source-neutral connected-root partitioning of reviewed words.

This is NOT a CSV parser, independent Swedish morphological gold, tokenizer
training, or an adaptation of the original EXP008 hash split. It is an
explicitly selected alternative split experiment using the same reviewed
record contract and full source/validation/test leakage safeguards.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from typing import Final

from experiments.real_swedish.preflight import (
    AuditedWord, BUCKETS, ReviewedAlias, ReviewedWord, SplitAudit,
    _cuts, _nfc, _nonempty, family_map,
)


SALT: Final[str] = "EXP050-connected-root-components-v1|"
MAX_COMPONENT_SHARE: Final[float] = 0.5


@dataclass(frozen=True)
class RootComponentEvidence:
    """Full original canonical-root grouping, visible to outside consumers."""

    representative: str
    canonical_roots: tuple[str, ...]
    original_source_ids: tuple[str, ...]
    cohort: str


@dataclass(frozen=True)
class RootComponentPlan:
    """Complete, source-bound split and every retained graph-component proof."""

    audit: SplitAudit
    components: tuple[RootComponentEvidence, ...]
    eligible_surfaces: int
    excluded_original_rows: int
    largest_component_words: int
    largest_component_fraction: float
    giant_component_warning: bool
    cohort_root_counts: tuple[tuple[str, int], ...]

    @property
    def retained_surfaces(self) -> int:
        return sum(len(rows) for rows in self.audit.cohorts.values())

    @property
    def component_count(self) -> int:
        return len(self.components)


def component_bucket(representative: str) -> str:
    """Independent frozen 65/15/20 component assignment; never tune to results."""
    _nonempty(representative, "component representative")
    fraction = int.from_bytes(
        hashlib.sha256((SALT + representative).encode("utf-8")).digest()[:8],
        "big",
    )
    if fraction < (65 * (1 << 64)) // 100:
        return "train"
    if fraction < (80 * (1 << 64)) // 100:
        return "validation"
    return "test"


def certify_connected_components(
    words: tuple[ReviewedWord, ...],
    aliases: tuple[ReviewedAlias, ...] = (),
    *,
    min_compounds: int = 50,
    min_controls: int = 50,
) -> RootComponentPlan:
    """Partition canonical root-cooccurrence components, exposing all evidence.

    A row with several reviewed roots adds edges among those roots. Every
    eligible word's roots therefore receive the *same* component assignment.
    Excluded ambiguous surfaces contribute NO graph edges. A giant group or
    inadequate train/validation/test support fails qualification, not source
    integrity. No hidden file read, model fitting or global state.
    """
    if type(words) is not tuple or not words:
        raise ValueError("nonempty immutable ReviewedWord tuple required")
    if type(aliases) is not tuple or any(type(a) is not ReviewedAlias for a in aliases):
        raise ValueError("reviewed aliases must be an immutable tuple")
    if (type(min_compounds) is not int or type(min_controls) is not int
            or min_compounds < 1 or min_controls < 1):
        raise ValueError("invalid strict-root cohort threshold")

    seen_ids: set[str] = set()
    grouped: dict[str, list[ReviewedWord]] = defaultdict(list)
    for row in words:
        if type(row) is not ReviewedWord:
            raise TypeError("expected ReviewedWord input")
        _nonempty(row.source_id, "source_id")
        if row.source_id in seen_ids:
            raise ValueError("duplicate source_id")
        seen_ids.add(row.source_id)
        if type(row.surface) is not str or not row.surface or not row.surface.strip():
            raise ValueError("surface must be nonempty")
        try:
            row.surface.encode("utf-8", "strict")
        except UnicodeEncodeError as exc:
            raise ValueError("surface contains invalid Unicode scalar") from exc
        if type(row.root_ids) is not tuple:
            raise ValueError("root_ids must be an immutable tuple")
        if any(type(r) is not str for r in row.root_ids):
            raise ValueError("root identities must be strings")
        if type(row.formation) is not str or row.formation not in (
                "compound", "derivation", "root", "other"):
            raise ValueError("unknown formation mechanism")
        _cuts(row.surface, row.boundaries)
        grouped[_nfc(row.surface)].append(row)

    # Reuse EXP008's *explicit alias* union without inventing root spellings.
    canonical = family_map(words, aliases)
    eligible: list[AuditedWord] = []
    exclusions: list[tuple[str, str]] = []
    for _, surface_rows in sorted(grouped.items()):
        entries = sorted(surface_rows, key=lambda x: x.source_id)
        if any(row.surface != entries[0].surface for row in entries):
            reason = "normalization_variant_needs_review"
        elif any(not row.root_ids for row in entries):
            reason = "missing_reviewed_roots"
        else:
            signatures = {
                (row.boundaries, row.formation,
                 tuple(canonical[r] for r in row.root_ids))
                for row in entries
            }
            if len(signatures) != 1:
                reason = "ambiguous_surface_analysis"
            elif entries[0].formation == "compound" and not entries[0].boundaries:
                reason = "compound_without_boundary"
            elif entries[0].formation == "compound" and len(entries[0].root_ids) < 2:
                reason = "compound_without_two_reviewed_roots"
            elif entries[0].formation == "root" and entries[0].boundaries:
                reason = "root_lexeme_has_boundaries"
            else:
                reason = None
        if reason is not None:
            exclusions.extend((row.source_id, reason) for row in entries)
            continue
        row = entries[0]
        eligible.append(AuditedWord(
            row.source_id, row.surface,
            tuple(canonical[root] for root in row.root_ids),
            row.boundaries, row.formation,
            tuple(x.source_id for x in entries),
        ))

    # Union-find is deterministic: always retain the least original root ID
    # as a canonical component representative. No cohort is assigned before
    # all eligible original root co-occurrences have been registered.
    parents: dict[str, str] = {}

    def find(root: str) -> str:
        parents.setdefault(root, root)
        cursor = root
        while parents[cursor] != cursor:
            cursor = parents[cursor]
        representative = cursor
        cursor = root
        while parents[cursor] != cursor:
            parent = parents[cursor]
            parents[cursor] = representative
            cursor = parent
        return representative

    def join(left: str, right: str) -> None:
        a, b = find(left), find(right)
        if a != b:
            parents[max(a, b)] = min(a, b)

    for word in eligible:
        for root in word.canonical_roots:
            find(root)
        for root in word.canonical_roots[1:]:
            join(word.canonical_roots[0], root)

    component_roots: dict[str, set[str]] = defaultdict(set)
    component_words: dict[str, list[AuditedWord]] = defaultdict(list)
    for root in sorted(parents):
        component_roots[find(root)].add(root)
    for word in eligible:
        component_words[find(word.canonical_roots[0])].append(word)

    cohorts: dict[str, list[AuditedWord]] = {bucket: [] for bucket in BUCKETS}
    components: list[RootComponentEvidence] = []
    for representative in sorted(component_roots):
        rows = component_words[representative]
        cohort = component_bucket(representative)
        cohorts[cohort].extend(rows)
        components.append(RootComponentEvidence(
            representative,
            tuple(sorted(component_roots[representative])),
            tuple(sorted(source_id for row in rows
                         for source_id in row.duplicate_ids)),
            cohort,
        ))
    for rows in cohorts.values():
        rows.sort(key=lambda word: (_nfc(word.surface), word.source_id))

    # Assert group-disjoint roots and surfaces independently of the
    # construction; never classify a word as strict-root held out merely
    # because a hash/metadata field said so.
    seen_surfaces: set[str] = set()
    root_sets: dict[str, set[str]] = {}
    for cohort, rows in cohorts.items():
        root_sets[cohort] = {r for word in rows for r in word.canonical_roots}
        for word in rows:
            surface = _nfc(word.surface)
            if surface in seen_surfaces:
                raise AssertionError("normalized surface leaked between cohorts")
            seen_surfaces.add(surface)
    for i, a in enumerate(BUCKETS):
        for b in BUCKETS[i + 1:]:
            if root_sets[a] & root_sets[b]:
                raise AssertionError("canonical reviewed root leaked between cohorts")

    # Preserve the original EXP008 input-manifest representation verbatim.
    # This digest authenticates neither publisher bytes nor human annotation.
    manifest = {
        "rows": [(w.source_id, w.surface, w.root_ids, w.boundaries, w.formation)
                 for w in sorted(words, key=lambda row: row.source_id)],
        "reviewed_aliases": sorted((a.left, a.right, a.evidence) for a in aliases),
    }
    manifest_sha256 = hashlib.sha256(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8"),
    ).hexdigest()

    counts = {
        cohort: dict(sorted(Counter(word.formation for word in cohorts[cohort]).items()))
        for cohort in BUCKETS
    }
    test = cohorts["test"]
    compounds = sum(word.formation == "compound" for word in test)
    controls = sum(word.formation == "root" for word in test)
    largest = max((len(group) for group in component_words.values()), default=0)
    largest_fraction = largest / len(eligible) if eligible else 0.
    giant = largest_fraction > MAX_COMPONENT_SHARE
    original_fit = all(counts[cohort].get("compound", 0) > 0
                       for cohort in ("train", "validation"))
    qualified = (
        compounds >= min_compounds and controls >= min_controls
        and original_fit and not giant
    )

    audit = SplitAudit(
        {cohort: tuple(cohorts[cohort]) for cohort in BUCKETS},
        tuple(sorted(exclusions)), manifest_sha256, len(words), len(grouped),
        len(set(canonical.values())), compounds, controls, qualified, counts,
    )
    retained_source_ids = {
        source_id for rows in audit.cohorts.values()
        for row in rows for source_id in row.duplicate_ids
    }
    excluded_source_ids = {source_id for source_id, _ in exclusions}
    if (retained_source_ids & excluded_source_ids
            or retained_source_ids | excluded_source_ids != seen_ids):
        raise AssertionError("source IDs were dropped or counted twice")

    return RootComponentPlan(
        audit, tuple(components), len(eligible), len(exclusions),
        largest, largest_fraction, giant,
        tuple((cohort, len(root_sets[cohort])) for cohort in BUCKETS),
    )
