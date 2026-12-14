"""EXP010: root-graph feasibility and cluster-robust evaluation diagnostics.

No network I/O, model fitting, source schema inference, or publisher data.
This optional experiment module is importable with PYTHONPATH that includes
experiments/real_swedish; it reuses that experiment's reviewed-record schema.
"""

from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import random
import unicodedata
from typing import Mapping, Sequence

from preflight import (AuditedWord, ReviewedAlias, ReviewedWord, family_map,
                       score)

BUCKETS = ("train", "validation", "test")
COMPONENT_SALT = "EXP010-connected-root-v1|"


def _identity(value: str) -> str:
    if type(value) is not str or not value.strip() or unicodedata.normalize("NFC", value) != value:
        raise ValueError("root/source identity must be nonempty NFC string")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError("root/source identity must be valid Unicode") from exc
    return value


def connected_row_groups(root_sets: Sequence[tuple[str, ...]]) -> tuple[tuple[int, ...], ...]:
    """Public reusable exact connected components over rows sharing roots.

    Return row-index tuples sorted by first original index; a row's repeated
    occurrence of one root does not increase component size. Input root sets
    must be canonicalized already; alias mappings are the caller's responsibility.
    """
    if not isinstance(root_sets, (tuple, list)):
        raise ValueError("expected ordered root tuples")
    parent: dict[str, str] = {}

    def find(root: str) -> str:
        parent.setdefault(root, root)
        current = root
        while parent[current] != current:
            current = parent[current]
        leader = current
        current = root
        while parent[current] != current:
            nxt = parent[current]
            parent[current] = leader
            current = nxt
        return leader

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    normalized: list[tuple[str, ...]] = []
    for roots in root_sets:
        if not isinstance(roots, tuple) or not roots:
            raise ValueError("each word must supply reviewed canonical root IDs")
        found = tuple(sorted({_identity(root) for root in roots}))
        normalized.append(found)
        for root in found[1:]:
            union(found[0], root)
    groups: dict[str, list[int]] = defaultdict(list)
    for i, roots in enumerate(normalized):
        groups[find(roots[0])].append(i)
    return tuple(sorted((tuple(indices) for indices in groups.values()), key=lambda x: x[0]))


def component_bucket(canonical_roots: tuple[str, ...]) -> str:
    """One fixed SHA-256 decision for a *complete* canonical root component."""
    if not isinstance(canonical_roots, tuple) or not canonical_roots:
        raise ValueError("nonempty canonical root component required")
    roots = tuple(sorted(set(_identity(r) for r in canonical_roots)))
    if roots != canonical_roots:
        raise ValueError("component roots must be sorted unique canonical IDs")
    raw = json.dumps(roots, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    point = int.from_bytes(hashlib.sha256(COMPONENT_SALT.encode() + raw).digest()[:8], "big")
    if point < (65 * (1 << 64)) // 100:
        return "train"
    if point < (80 * (1 << 64)) // 100:
        return "validation"
    return "test"


@dataclass(frozen=True)
class Component:
    roots: tuple[str, ...]
    word_ids: tuple[str, ...]  # representative IDs of unique normalized surfaces
    source_ids: tuple[str, ...]  # every original source ID, including consistent duplicate analyses
    compounds: int
    controls: int


@dataclass(frozen=True)
class GraphAudit:
    components: tuple[Component, ...]
    assigned_sources: dict[str, tuple[str, ...]]
    by_bucket: dict[str, dict[str, int]]
    input_manifest_sha256: str  # author-review manifest digest, NOT original publisher CSV hash
    source_rows: int
    unique_surfaces: int
    largest_component_word_share: float
    no_exclusion_three_way_possible: bool  # structural necessary and sufficient for nonempty partitions only
    hashed_assignment_qualified: bool  # EXP010 exploratory split; not EXP008 frozen root-hash primary test


def audit_connectivity(words: tuple[ReviewedWord, ...],
                       aliases: tuple[ReviewedAlias, ...] = (),
                       *, min_compounds: int = 50,
                       min_controls: int = 50,
                       min_clusters: int = 10) -> GraphAudit:
    """Audit whether *all reviewed words* can be retained without root leakage.

    Duplicate normalized spellings require the SAME verbatim surface, cuts,
    canonical root occurrences and word-formation class; otherwise fail closed.
    No training/validation/test outcomes are read, predicted or optimized.
    """
    if not isinstance(words, tuple) or not words:
        raise ValueError("nonempty immutable tuple of reviewed words required")
    if not isinstance(aliases, tuple):
        raise ValueError("aliases must be an immutable tuple")
    if any(type(x) is not int or x < 1 for x in (min_compounds, min_controls, min_clusters)):
        raise ValueError("minimum support thresholds must be positive integers")
    from preflight import _cuts  # same well-tested Unicode codepoint contract
    families = family_map(words, aliases)
    all_ids: set[str] = set()
    surfaces: dict[str, tuple[ReviewedWord, tuple[str, ...], list[str]]] = {}
    for word in words:
        _identity(word.source_id)
        if word.source_id in all_ids:
            raise ValueError("duplicate source ID")
        all_ids.add(word.source_id)
        if type(word.surface) is not str or not word.surface.strip():
            raise ValueError("missing surface")
        try:
            word.surface.encode("utf-8", "strict")
        except UnicodeEncodeError as exc:
            raise ValueError("invalid surface Unicode") from exc
        if word.formation not in ("compound", "root", "derivation", "other"):
            raise ValueError("unknown formation")
        _cuts(word.surface, word.boundaries)
        if not isinstance(word.root_ids, tuple) or not word.root_ids:
            raise ValueError("missing reviewed root family")
        if word.formation == "compound" and (len(word.root_ids) < 2 or not word.boundaries):
            raise ValueError("compound requires two occurrences and observed boundary")
        if word.formation == "root" and word.boundaries:
            raise ValueError("root-only control cannot have a morpheme boundary")
        canonical = tuple(families[r] for r in word.root_ids)
        key = unicodedata.normalize("NFC", word.surface)
        prior = surfaces.get(key)
        if prior is not None:
            first, previous, duplicate_ids = prior
            if (first.surface, first.boundaries, first.formation, previous) != (word.surface, word.boundaries, word.formation, canonical):
                raise ValueError("ambiguous/normalization-variant surface must be reviewed first")
            duplicate_ids.append(word.source_id)
        else:
            surfaces[key] = (word, canonical, [word.source_id])
    # Sort by normalized surface and source ID, independent of input order.
    rows = tuple(sorted(surfaces.values(), key=lambda p: (unicodedata.normalize("NFC", p[0].surface), p[0].source_id)))
    root_sets = tuple(roots for _, roots, _ in rows)
    index_groups = connected_row_groups(root_sets)
    components: list[Component] = []
    assigned: dict[str, list[str]] = {bucket: [] for bucket in BUCKETS}
    bucket_counts: dict[str, dict[str, int]] = {bucket: {"words": 0, "compounds": 0, "controls": 0, "clusters": 0} for bucket in BUCKETS}
    for indices in index_groups:
        member_roots = tuple(sorted({root for i in indices for root in rows[i][1]}))
        member_words = tuple(sorted(min(rows[i][2]) for i in indices))
        source_ids = tuple(sorted(source for i in indices for source in rows[i][2]))
        compounds = sum(rows[i][0].formation == "compound" for i in indices)
        controls = sum(rows[i][0].formation == "root" for i in indices)
        components.append(Component(member_roots, member_words, source_ids, compounds, controls))
        bucket = component_bucket(member_roots)
        assigned[bucket].extend(source_ids)
        bucket_counts[bucket]["words"] += len(indices)
        bucket_counts[bucket]["compounds"] += compounds
        bucket_counts[bucket]["controls"] += controls
        bucket_counts[bucket]["clusters"] += 1
    # Graph-theoretic strict root separation certificate.
    assigned_sets = {bucket: {root for comp in components if component_bucket(comp.roots) == bucket for root in comp.roots} for bucket in BUCKETS}
    for index, left in enumerate(BUCKETS):
        for right in BUCKETS[index + 1:]:
            if assigned_sets[left] & assigned_sets[right]:
                raise AssertionError("root-family leakage across EXP010 component buckets")
    if sum(len(s) for s in assigned.values()) != len(words):
        raise AssertionError("zero-exclusion assignment lost a reviewed source ID")
    snapshot = {
        "rows": [(w.source_id, w.surface, w.root_ids, w.boundaries, w.formation) for w in sorted(words, key=lambda x: x.source_id)],
        "aliases": sorted((a.left, a.right, a.evidence) for a in aliases),
    }
    digest = hashlib.sha256(json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    test = bucket_counts["test"]
    qualified = (bucket_counts["train"]["compounds"] > 0 and
                 bucket_counts["validation"]["compounds"] > 0 and
                 test["compounds"] >= min_compounds and test["controls"] >= min_controls and
                 test["clusters"] >= min_clusters)
    return GraphAudit(tuple(sorted(components, key=lambda c: c.roots)),
                      {key: tuple(sorted(ids)) for key, ids in assigned.items()},
                      bucket_counts, digest, len(words), len(rows),
                      max(len(c.word_ids) for c in components) / len(rows),
                      len(components) >= 3, qualified)


def boundary_word_f1(gold: tuple[int, ...], predicted: tuple[int, ...] | None) -> float:
    """Internal gap F1 for a positive-boundary compound; None is an error."""
    if not gold or not isinstance(gold, tuple) or any(type(x) is not int for x in gold) or tuple(sorted(set(gold))) != gold:
        raise ValueError("compound gold must have valid unique internal boundaries")
    if predicted is None:
        return 0.
    if not isinstance(predicted, tuple) or any(type(x) is not int for x in predicted) or tuple(sorted(set(predicted))) != predicted:
        raise ValueError("predicted gaps must be a sorted unique integer tuple or None")
    hits = len(set(gold).intersection(predicted))
    return 2 * hits / (len(gold) + len(predicted))


def cluster_bootstrap_delta(rows: tuple[AuditedWord, ...],
                            a: Mapping[str, tuple[int, ...] | None],
                            b: Mapping[str, tuple[int, ...] | None],
                            *, repetitions: int = 2000,
                            seed: int = 1011,
                            min_clusters: int = 10) -> dict[str, object]:
    """Paired component-cluster 95% CI for the *word-weighted* macro-F1 delta.

    Sample independent root-cooccurrence components, *not individual words*.
    Root-only controls define connectivity but contribute no compound-F1 terms.
    If fewer than min_clusters compound-bearing groups exist, CI is None.
    """
    if not isinstance(rows, tuple) or not rows:
        raise ValueError("nonempty immutable audited rows required")
    if any(type(v) is not int or v < minimum for v, minimum in ((repetitions, 100), (min_clusters, 2))):
        raise ValueError("invalid bootstrap/cluster thresholds")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if len({word.source_id for word in rows}) != len(rows):
        raise ValueError("duplicate audited row identity")
    # Both maps are admitted through exactly the earlier EXP008 scorer.
    score(rows, a)
    score(rows, b)
    groups = connected_row_groups(tuple(word.canonical_roots for word in rows))
    weighted: list[tuple[float, int]] = []
    for group in groups:
        deltas = [boundary_word_f1(rows[i].boundaries, a[rows[i].source_id]) -
                  boundary_word_f1(rows[i].boundaries, b[rows[i].source_id])
                  for i in group if rows[i].formation == "compound"]
        if deltas:
            weighted.append((sum(deltas), len(deltas)))
    if not weighted:
        raise ValueError("no compound boundaries to evaluate")
    n_words = sum(k for _, k in weighted)
    observed = sum(tot for tot, _ in weighted) / n_words
    result: dict[str, object] = {
        "compound_n": n_words,
        "compound_clusters": len(weighted),
        "delta_word_macro_f1": observed,
        "qualified": len(weighted) >= min_clusters,
        "reason": None if len(weighted) >= min_clusters else "too_few_independent_clusters",
        "ci95_low": None,
        "ci95_high": None,
        "seed": seed,
        "bootstrap_repetitions": 0 if len(weighted) < min_clusters else repetitions,
    }
    if len(weighted) < min_clusters:
        return result
    rng = random.Random(seed)
    n_clusters = len(weighted)
    samples = []
    for _ in range(repetitions):
        total = count = 0
        for _ in range(n_clusters):
            summation, size = weighted[rng.randrange(n_clusters)]
            total += summation
            count += size
        samples.append(total / count)
    samples.sort()
    result["ci95_low"] = samples[int(0.025 * repetitions)]
    result["ci95_high"] = samples[min(repetitions - 1, int(0.975 * repetitions))]
    return result
