"""Private source-reference compound qualification (no training or row output).

Publisher labels are automatic extraction, not expert-adjudicated gold.
Only the aggregate report is suitable for the approved publication scope.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import csv
from hashlib import sha256
import io
import json
import unicodedata

from .morphology_partition import _digest
from .morphology_source_preflight import _norm
from .morphology_development import DerivationVeto, TaskQuery
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer


@dataclass(frozen=True)
class Reference:
    word: str = field(repr=False)
    parts: tuple[str, ...] = field(repr=False)
    positive: bool

    @property
    def boundaries(self):
        return tuple(sum(map(len, self.parts[:i])) for i in range(1, len(self.parts)))


def read_reference(raw, receipt_raw, *, receipt_sha256, filename):
    """Match native byte-verification receipt before interpreting Swedish only."""
    if sha256(receipt_raw).hexdigest() != receipt_sha256:
        raise ValueError("receipt digest mismatch")
    receipt = json.loads(receipt_raw)
    if (receipt.get("source_id") != "TOK-D066" or receipt.get("original_filename") != filename
            or receipt.get("sha256") != sha256(raw).hexdigest()
            or receipt.get("bytes_verified") != len(raw)
            or "no training" not in receipt.get("operator_use_scope", "")):
        raise ValueError("source receipt does not bind approved original")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    if reader.fieldnames != ["word", "norm", "segmentation", "type", "lang"]:
        raise ValueError("unexpected source schema")
    counts = Counter()
    grouped = defaultdict(set)
    for row in reader:
        if row["lang"] != "sv":
            continue
        if None in row or None in row.values() or row["type"] not in ("positive", "negative"):
            raise ValueError("invalid Swedish row")
        label = row["type"]
        counts[label] += 1
        word = row["word"]
        parts = tuple(row["segmentation"].split("-"))
        positive = label == "positive"
        if "".join(parts) != word or positive != (len(parts) > 1):
            raise ValueError("nonreversible source label")
        if not (2 <= len(word) <= 128 and all(p.isalpha() and
                unicodedata.is_normalized("NFC", p) for p in parts)):
            counts["ineligible_surface"] += 1
            continue
        grouped[_norm(word)].add(Reference(word, parts, positive))
    accepted = []
    for group in grouped.values():
        if len(group) != 1:
            counts["conflicting_targets"] += 1
        else:
            accepted.append(next(iter(group)))
    accepted = tuple(sorted(accepted, key=lambda x: (_norm(x.word), x.parts)))
    counts["accepted_unique"] = len(accepted)
    return accepted, dict(counts)


def _identity(rows):
    return _digest([(r.word, r.parts, r.positive) for r in rows])


def _totals(rows):
    return {"positive": sum(r.positive for r in rows),
            "negative": sum(not r.positive for r in rows),
            "sha256": _identity(rows)}


@dataclass(frozen=True)
class Cohorts:
    development: tuple = field(repr=False)
    validation: tuple = field(repr=False)
    strict: tuple = field(repr=False)
    report: dict


def select_cohorts(train, valid, *, exposure, primary):
    """Target-level novelty required; strict constituent-level novelty separate.

    Exclude every primary graph target (any arm), reserved/excluded constituent
    families, and any validation target occurring as a publisher train target
    or component. Development cannot see validation target labels or words.
    Common known constituents are legitimate inference inputs, not evidence of
    novel constituent generalization; strict controls exclude them separately.
    """
    exposed = frozenset(_norm(w) for w in exposure)
    train_vocab = {_norm(w) for r in train for w in (r.word, *r.parts)}
    valid_targets = {_norm(r.word) for r in valid}
    valid_components = {_norm(p) for r in valid if r.positive for p in r.parts}
    counts = {"development": Counter(), "validation": Counter()}
    def eligibility(r, *, developing):
        target = _norm(r.word)
        components = {_norm(p) for p in r.parts} if r.positive else set()
        if target in exposed:
            return "prior_exposed_target"
        if primary.partition_of(target) is not None:
            return "primary_graph_target"
        if any(primary.partition_of(c) in ("heldout", "excluded") for c in components):
            return "reserved_or_excluded_component"
        if developing and ({target} | components) & (valid_targets | valid_components):
            return "validation_lexical_overlap"
        if not developing and target in train_vocab:
            return "publisher_train_target_overlap"
        return "kept"
    arms = []
    for name, rows in (("development", train), ("validation", valid)):
        kept = []
        for r in rows:
            reason = eligibility(r, developing=name == "development")
            counts[name][reason + ("_positive" if r.positive else "_negative")] += 1
            if reason == "kept":
                kept.append(r)
        arms.append(tuple(kept))
    dev, val = arms
    strict = tuple(r for r in val if not r.positive or all(
        _norm(p) not in exposed and _norm(p) not in train_vocab
        and primary.partition_of(p) is None for p in r.parts))
    return Cohorts(dev, val, strict, {
        "development": _totals(dev), "validation": _totals(val), "strict": _totals(strict),
        "dispositions": {k: dict(v) for k, v in counts.items()},
        "exposure_sha256": _digest(sorted(exposed)),
        "primary_partition_sha256": primary.report()["partition_sha256"],
        "strict_is_subset_not_independent_vote": True})


# Fixed research configurations; do not modify after scoring validation.
CONFIGS = {
    "baseline": {},
    "conservative": {"min_lexeme_length": 3, "max_parts": 3,
                     "split_penalty": 1.0, "whole_bonus": 0.5},
    "allomorphs": {"min_lexeme_length": 3, "max_parts": 3,
                   "split_penalty": 1.0, "whole_bonus": 0.5,
                   "allow_drop_final_vowel": True, "allow_replace_final_a": True,
                   "allow_a": True, "allow_degemination": True},
    "allomorphs_head": {"min_lexeme_length": 3, "max_parts": 3,
                        "split_penalty": 1.0, "whole_bonus": 0.5,
                        "allow_drop_final_vowel": True, "allow_replace_final_a": True,
                        "allow_a": True, "allow_degemination": True,
                        "allow_head_inflection": True},
    "cautious_edits": {"min_lexeme_length": 4, "max_parts": 3,
                       "split_penalty": 1.0, "whole_bonus": 0.5,
                       "allow_drop_final_vowel": True, "allow_replace_final_a": True,
                       "allow_degemination": True, "edit_penalty": 1.0},
}
MIN_POSITIVE = 100
MIN_NEGATIVE = 50
MIN_STRICT_POSITIVE = 20
MAX_FALSE_SPLIT_INCREASE = 0.05
MIN_EXACT_GAIN = 0.05


def build(entries, name):
    config = CONFIGS[name]
    minimum = config.get("min_lexeme_length", 2)
    compound = CompoundTokenizer({w: 10.0 for w in entries if minimum <= len(w) <= 128},
                                 **config)
    morphology = MorphologyAnalyzer(entries, rule_profile="productive")
    return compound, DerivationVeto(compound, TaskQuery(morphology, "derivation")), morphology


def score(rows, baseline, candidate, morphology):
    """Compute paired aggregate changes; never emit word/labels."""
    counters = Counter()
    for r in rows:
        a, b = baseline.analyze(r.word)[0], candidate.analyze(r.word)[0]
        if not a.verify_round_trip() or not b.verify_round_trip():
            raise ValueError("irreversible analysis")
        ga = a.is_compound and a.boundaries == r.boundaries
        gb = b.is_compound and b.boundaries == r.boundaries
        label = "positive" if r.positive else "negative"
        counters[label] += 1
        for arm, x, exact in (("baseline", a, ga), ("candidate", b, gb)):
            counters[f"{arm}_{label}_recognized_split"] += x.is_compound
            counters[f"{arm}_{label}_exact"] += exact if r.positive else not x.is_compound
            counters[f"{arm}_{label}_unknown"] += x.status == "unknown"
        ca, cb = (ga, gb) if r.positive else (not a.is_compound, not b.is_compound)
        counters[f"{label}_gained"] += cb and not ca
        counters[f"{label}_lost"] += ca and not cb
        if not r.positive:
            m = morphology.analyze_derivation(r.word)
            counters["negative_derivation_unique"] += not m.ambiguous and not m.unknown
            counters["negative_derivation_ambiguous"] += m.ambiguous
    return dict(counters)


def meets_gate(report):
    p, n = report.get("positive", 0), report.get("negative", 0)
    if p < MIN_POSITIVE or n < MIN_NEGATIVE:
        return False
    gain = (report["candidate_positive_exact"] - report["baseline_positive_exact"]) / p
    harm = (report["candidate_negative_recognized_split"] -
            report["baseline_negative_recognized_split"]) / n
    return gain >= MIN_EXACT_GAIN and harm <= MAX_FALSE_SPLIT_INCREASE
