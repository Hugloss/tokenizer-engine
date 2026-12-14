"""EXP008: source-neutral root-family holdout and boundary scoring audit.

Accepts *reviewed, already parsed* word records. This does not read or infer the
CoDeRooMor CSV schema, download publisher data, or provide a tokenizer model.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import random
import unicodedata
from typing import Mapping

SALT = "EXP008-root-partition-v1|"
BUCKETS = ("train", "validation", "test")


@dataclass(frozen=True)
class ReviewedWord:
    source_id: str
    surface: str
    root_ids: tuple[str, ...]
    boundaries: tuple[int, ...]  # strictly internal Unicode codepoint gaps
    formation: str  # "compound", "derivation", "root", or reviewed other


@dataclass(frozen=True)
class ReviewedAlias:
    left: str
    right: str
    evidence: str  # nonempty stable, human-reviewed source reference


@dataclass(frozen=True)
class AuditedWord:
    source_id: str
    surface: str
    canonical_roots: tuple[str, ...]
    boundaries: tuple[int, ...]
    formation: str
    duplicate_ids: tuple[str, ...]


@dataclass(frozen=True)
class SplitAudit:
    cohorts: dict[str, tuple[AuditedWord, ...]]
    exclusions: tuple[tuple[str, str], ...]  # source_id, reason
    input_manifest_sha256: str  # NOT a publisher-byte SHA256
    source_rows: int
    unique_surfaces: int
    unique_families: int
    eligible_test_compounds: int
    eligible_test_controls: int
    strict_root_qualified: bool
    cohort_formation_counts: dict[str, dict[str, int]]


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def _nonempty(s: str, field: str) -> str:
    if not isinstance(s, str) or not s or not s.strip():
        raise ValueError(f"{field} must be a nonempty string")
    if _nfc(s) != s:
        raise ValueError(f"{field} must be NFC-normalized for identity")
    try:
        s.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{field} must contain valid Unicode scalar values") from exc
    return s


def _cuts(surface: str, gaps: tuple[int, ...]) -> None:
    if not isinstance(gaps, tuple) or any(type(g) is not int for g in gaps):
        raise ValueError("boundaries must be a tuple of integer codepoint gaps")
    if not all(0 < gap < len(surface) for gap in gaps):
        raise ValueError("boundaries outside word interior")
    if tuple(sorted(set(gaps))) != gaps:
        raise ValueError("boundaries must be unique and strictly increasing")
    if any(unicodedata.combining(surface[g]) for g in gaps):
        raise ValueError("boundary splits a combining-mark sequence")


def byte_offsets_for_gaps(surface: str, gaps: tuple[int, ...]) -> tuple[int, ...]:
    """Use tokenizer-engine's reversible codec for codepoint->UTF-8 conversion."""
    _cuts(surface, gaps)
    from tokenizer_engine.utf8 import encode_utf8
    encoded = encode_utf8(surface)  # strict bytes, no normalization/replacement
    return tuple(encoded.codepoint_byte_offsets[gap] for gap in gaps)


def family_map(words: tuple[ReviewedWord, ...], aliases: tuple[ReviewedAlias, ...] = ()) -> dict[str, str]:
    """Union only explicitly reviewed allomorph aliases, never fuzzy spellings."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        cur = x
        while parent[cur] != cur:
            cur = parent[cur]
        root = cur
        cur = x
        while parent[cur] != cur:
            nxt = parent[cur]
            parent[cur] = root
            cur = nxt
        return root

    for w in words:
        for r in w.root_ids:
            find(_nonempty(r, "root identity"))
    for edge in aliases:
        a, b = _nonempty(edge.left, "alias left"), _nonempty(edge.right, "alias right")
        _nonempty(edge.evidence, "alias evidence")
        if a not in parent or b not in parent:
            raise ValueError("alias references an unknown root identity")
        x, y = find(a), find(b)
        if x != y:
            parent[max(x, y)] = min(x, y)
    return {name: find(name) for name in sorted(parent)}


def family_bucket(root_identity: str) -> str:
    """Stable 64-bit SHA256 prefix; percentages 65/15/20."""
    normalized = _nonempty(root_identity, "root identity")
    fraction = int.from_bytes(hashlib.sha256((SALT + normalized).encode("utf-8")).digest()[:8], "big")
    if fraction < (65 * (1 << 64)) // 100:
        return "train"
    if fraction < (80 * (1 << 64)) // 100:
        return "validation"
    return "test"


def certify(words: tuple[ReviewedWord, ...], aliases: tuple[ReviewedAlias, ...] = (),
            *, min_compounds: int = 50, min_controls: int = 50) -> SplitAudit:
    if not words:
        raise ValueError("empty reviewed dataset is not a certified cohort")
    if not isinstance(words, tuple) or not isinstance(aliases, tuple):
        raise ValueError("provide immutable tuples of reviewed records")
    if type(min_compounds) is not int or type(min_controls) is not int or min(min_compounds, min_controls) < 1:
        raise ValueError("invalid strict-root cohort threshold")
    ids: set[str] = set()
    for w in words:
        _nonempty(w.source_id, "source_id")
        if w.source_id in ids:
            raise ValueError("duplicate source_id")
        ids.add(w.source_id)
        if not isinstance(w.surface, str) or not w.surface or not w.surface.strip():
            raise ValueError("surface must be nonempty")
        try:
            w.surface.encode("utf-8", "strict")
        except UnicodeEncodeError as exc:
            raise ValueError("surface contains a lone surrogate") from exc
        if not isinstance(w.root_ids, tuple):
            raise ValueError("root_ids must be a tuple")
        if w.formation not in ("compound", "derivation", "root", "other"):
            raise ValueError("unknown formation mechanism")
        _cuts(w.surface, w.boundaries)
    families = family_map(words, aliases)
    groups: dict[str, list[ReviewedWord]] = defaultdict(list)
    for w in words:
        groups[_nfc(w.surface)].append(w)
    cohort_rows: dict[str, list[AuditedWord]] = {k: [] for k in BUCKETS}
    exclusions: list[tuple[str, str]] = []
    for normalized_surface, records in sorted(groups.items()):
        rows = sorted(records, key=lambda x: x.source_id)
        # Distinct spellings with same NFC surface require reviewed offset mapping.
        if any(w.surface != rows[0].surface for w in rows):
            reason = "normalization_variant_needs_review"
        elif any(not w.root_ids for w in rows):
            reason = "missing_reviewed_roots"
        else:
            signatures = {
                (w.boundaries, w.formation, tuple(families[r] for r in w.root_ids))
                for w in rows
            }
            if len(signatures) != 1:
                reason = "ambiguous_surface_analysis"
            elif rows[0].formation == "compound" and not rows[0].boundaries:
                reason = "compound_without_boundary"
            elif rows[0].formation == "compound" and len(rows[0].root_ids) < 2:
                reason = "compound_without_two_reviewed_roots"
            elif rows[0].formation == "root" and rows[0].boundaries:
                reason = "root_lexeme_has_boundaries"
            else:
                roots = tuple(families[r] for r in rows[0].root_ids)
                buckets = {family_bucket(f) for f in roots}
                reason = "cross_bucket_root_families" if len(buckets) > 1 else None
        if reason:
            exclusions.extend((w.source_id, reason) for w in rows)
            continue
        rep = rows[0]
        key = next(iter(buckets))
        cohort_rows[key].append(AuditedWord(rep.source_id, rep.surface, roots,
                                            rep.boundaries, rep.formation,
                                            tuple(w.source_id for w in rows)))
    surfaces = set()
    split_roots: dict[str, set[str]] = {}
    for bucket, rows in cohort_rows.items():
        split_roots[bucket] = {r for w in rows for r in w.canonical_roots}
        for w in rows:
            normalized = _nfc(w.surface)
            if normalized in surfaces:
                raise AssertionError("surface leakage across cohorts")
            surfaces.add(normalized)
    for i, a in enumerate(BUCKETS):
        for b in BUCKETS[i+1:]:
            if split_roots[a] & split_roots[b]:
                raise AssertionError("canonical root-family leakage across cohorts")
    manifest = {
        "rows": [(w.source_id, w.surface, w.root_ids, w.boundaries, w.formation)
                 for w in sorted(words, key=lambda x: x.source_id)],
        "reviewed_aliases": sorted((a.left, a.right, a.evidence) for a in aliases),
    }
    digest = hashlib.sha256(json.dumps(manifest, ensure_ascii=False,
                                        sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    test = cohort_rows["test"]
    c = sum(w.formation == "compound" for w in test)
    controls = sum(w.formation == "root" for w in test)
    counts = {bucket: dict(sorted(Counter(w.formation for w in cohort_rows[bucket]).items()))
              for bucket in BUCKETS}
    fit_eligible = all(counts[bucket].get("compound", 0) > 0 for bucket in ("train", "validation"))
    return SplitAudit({k: tuple(v) for k, v in cohort_rows.items()},
                      tuple(sorted(exclusions)), digest, len(words), len(groups),
                      len(set(families.values())), c, controls,
                      c >= min_compounds and controls >= min_controls and fit_eligible,
                      counts)


def certify_shared_text_exposure(audit: SplitAudit, surfaces: tuple[str, ...]) -> str:
    """Require *exactly* the certified training surfaces for all fair baselines.

    Return a train-text manifest digest; not a source download checksum.
    No test/validation text may sneak into unsupervised tokenizer fitting.
    """
    if not isinstance(surfaces, tuple):
        raise ValueError("shared training text inventory must be immutable")
    expected = {_nfc(w.surface) for w in audit.cohorts["train"]}
    for surface in surfaces:
        if not isinstance(surface, str) or not surface:
            raise ValueError("invalid training word")
        if _nfc(surface) != surface:
            raise ValueError("training surfaces must match approved NFC spellings")
    if len(surfaces) != len(expected) or set(surfaces) != expected:
        raise ValueError("training text has missing, duplicated or non-train surfaces")
    data = json.dumps(sorted(expected), ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def certify_training_teacher_ids(audit: SplitAudit, teacher_ids: tuple[str, ...]) -> dict[str, int]:
    """Student auxiliary supervision may only use certified train word IDs.

    Allows teacher abstentions; a privileged inference teacher is an entirely
    separate analysis and must not be passed through this training-only gate.
    """
    if not isinstance(teacher_ids, tuple) or len(set(teacher_ids)) != len(teacher_ids):
        raise ValueError("teacher IDs must be a unique immutable tuple")
    source_to_surface = {source: word.source_id for word in audit.cohorts["train"]
                         for source in word.duplicate_ids}
    if any(source_id not in source_to_surface for source_id in teacher_ids):
        raise ValueError("teacher exposure includes validation/test/excluded/unknown word")
    covered_surfaces = {source_to_surface[source_id] for source_id in teacher_ids}
    return {"train_surfaces": len(audit.cohorts["train"]),
            "teacher_observed_surfaces": len(covered_surfaces),
            "teacher_abstained_surfaces": len(audit.cohorts["train"]) - len(covered_surfaces)}


def _word_score(gold: tuple[int, ...], pred: tuple[int, ...] | None) -> tuple[float, int, int, int]:
    if pred is None:
        return 0., 0, 0, len(gold)  # abstention is a scored failure
    tp = len(set(gold) & set(pred))
    fp = len(pred) - tp
    fn = len(gold) - tp
    f1 = (2 * tp / (2 * tp + fp + fn)) if 2 * tp + fp + fn else 1.
    return f1, tp, fp, fn


def score(rows: tuple[AuditedWord, ...],
          predictions: Mapping[str, tuple[int, ...] | None]) -> dict[str, int | float | None]:
    """Never drop abstentions or change cohort denominators post hoc."""
    ids = {w.source_id for w in rows}
    if set(predictions) != ids:
        raise ValueError("predictions must cover exactly the certified cohort IDs")
    compound_scores: list[float] = []
    tp = fp = fn = exact = abstentions = observed = controls = control_correct = 0
    for w in rows:
        pred = predictions[w.source_id]
        if pred is None:
            abstentions += 1
        else:
            _cuts(w.surface, pred)
            observed += 1
        exact += int(pred is not None and pred == w.boundaries)
        if w.formation == "compound":
            if not w.boundaries:
                raise ValueError("compound without a gold boundary")
            f1, good, extra, missing = _word_score(w.boundaries, pred)
            compound_scores.append(f1)
            tp += good
            fp += extra
            fn += missing
        elif w.formation == "root":
            controls += 1
            control_correct += int(pred == ())
    return {
        "n": len(rows), "observed": observed, "abstained": abstentions,
        "compound_n": len(compound_scores),
        "compound_macro_f1": sum(compound_scores) / len(compound_scores) if compound_scores else None,
        "compound_micro_f1": (2*tp / (2*tp+fp+fn)) if 2*tp+fp+fn else None,
        "compound_tp": tp, "compound_fp": fp, "compound_fn": fn,
        "exact_word_accuracy": exact / len(rows) if rows else None,
        "root_control_n": controls,
        "root_control_never_split_accuracy": control_correct / controls if controls else None,
    }


def paired_bootstrap_delta(rows: tuple[AuditedWord, ...],
                           predictions_a: Mapping[str, tuple[int, ...] | None],
                           predictions_b: Mapping[str, tuple[int, ...] | None],
                           *, seed: int = 8008, repetitions: int = 2000) -> dict[str, float | int]:
    """Paired, reproducible word bootstrap; a-minus-b on compounds only."""
    if type(repetitions) is not int or repetitions < 100:
        raise ValueError("at least 100 bootstrap repetitions required")
    score(rows, predictions_a)
    score(rows, predictions_b)
    diffs = [_word_score(w.boundaries, predictions_a[w.source_id])[0] -
             _word_score(w.boundaries, predictions_b[w.source_id])[0]
             for w in rows if w.formation == "compound"]
    if not diffs:
        raise ValueError("no eligible compound examples")
    rng = random.Random(seed)
    n = len(diffs)
    samples = sorted(sum(diffs[rng.randrange(n)] for _ in range(n))/n
                     for _ in range(repetitions))
    return {"compound_n": n, "delta_macro_f1": sum(diffs)/n,
            "ci95_low": samples[int(.025*repetitions)],
            "ci95_high": samples[min(repetitions-1, int(.975*repetitions))],
            "seed": seed, "bootstrap_repetitions": repetitions}
