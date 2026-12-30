"""Offline C7/C8 evaluation mechanics. No dataset discovery, loading or training."""

from collections import Counter
from dataclasses import dataclass

from tokenizer_engine.morphology import MorphAnalysis, MorphRelation, FormRef


@dataclass(frozen=True)
class Case:
    surface: str
    kind: str
    base: str
    features: tuple[tuple[str, str], ...]

    def __post_init__(self):
        if self.kind not in ("inflection", "derivation"):
            raise ValueError("expected inflection or derivation")
        source = self.surface if self.kind == "derivation" else self.base
        gold = MorphRelation(FormRef(self.surface, source), FormRef(self.base, self.base),
                             self.kind, features=self.features)
        object.__setattr__(self, "features", gold.features)


def _rate(count, n):
    return count / n if n else None


def _lexeme(result):
    if result.unknown or result.ambiguous:
        return None
    r = result.relations[0]
    if r.kind in ("lemma_of", "inflection"):
        return r.target.lemma, r.target.pos
    return None


def _top(model, word):
    top = model.analyze(word, top_k=1)[0]
    if top.word != word or not top.verify_round_trip():
        raise ValueError("compound round trip failed")
    return top


def _split(model, word):
    top = _top(model, word)
    return len(top.pieces) > 1 and top.status in ("recognized", "partial"), top.status


def _distinct_pairs(distinct_pairs):
    pairs = []
    seen = set()
    for pair in distinct_pairs:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("invalid pair")
        left, right = pair
        if not all(type(t) is str and t.strip() for t in (left, right)):
            raise ValueError("invalid pair")
        key = frozenset((left, right))
        if left == right or key in seen:
            raise ValueError("duplicate or reflexive control")
        seen.add(key)
        pairs.append((left, right))
    return pairs


def _score_pairs(pairs, outputs):
    resolved = errors = 0
    for a, b in pairs:
        left, right = _lexeme(outputs[a]), _lexeme(outputs[b])
        if left is not None and right is not None:
            resolved += 1
            errors += left == right
    return dict(total=len(pairs), resolved=resolved, false_merges=errors,
                coverage=_rate(resolved, len(pairs)),
                error_rate=_rate(errors, len(pairs)),
                conditional_error=_rate(errors, resolved))


def _analyze_surfaces(surfaces, analyzer):
    outputs = {}
    for word in sorted(surfaces):
        result = analyzer.analyze(word)
        if not isinstance(result, MorphAnalysis) or result.surface != word:
            raise ValueError("misaligned morphology result")
        outputs[word] = result
    return outputs


def evaluate_distinct_pairs(distinct_pairs, *, analyzer):
    """Score independently supplied lexical-identity controls without gold cases."""
    pairs = _distinct_pairs(distinct_pairs)
    outputs = _analyze_surfaces({word for pair in pairs for word in pair}, analyzer)
    return _score_pairs(pairs, outputs)


def evaluate(cases, distinct_pairs, *, analyzer, baseline, candidate):
    """The caller supplies reviewed distinct-lexeme controls and frozen analyzers."""
    cases = tuple(cases)
    surfaces = {c.surface for c in cases}
    if not cases or len(surfaces) != len(cases):
        raise ValueError("empty or duplicate surface cohort")
    pairs = _distinct_pairs(distinct_pairs)
    surfaces.update(word for pair in pairs for word in pair)
    outputs = _analyze_surfaces(surfaces, analyzer)

    report = {}
    for kind in ("inflection", "derivation"):
        rows = [c for c in cases if c.kind == kind]
        n = len(rows)
        counts = Counter()
        for row in rows:
            result = outputs[row.surface]
            if result.unknown:
                counts["unknown"] += 1
            elif result.ambiguous:
                counts["ambiguous"] += 1
            else:
                r = result.relations[0]
                if (r.kind, r.target.lemma) == (kind, row.base):
                    counts["base"] += 1
                    counts["exact"] += r.features == row.features
        report[kind] = dict(total=n, unknown=counts["unknown"], ambiguous=counts["ambiguous"],
                            coverage=_rate(n - counts["unknown"] - counts["ambiguous"], n),
                            base_correct=counts["base"], exact_correct=counts["exact"],
                            base_accuracy=_rate(counts["base"], n),
                            exact_accuracy=_rate(counts["exact"], n))
    report["distinct_pairs"] = _score_pairs(pairs, outputs)
    splits = Counter()
    for row in cases:
        if row.kind != "derivation":
            continue
        first, status = _split(baseline, row.surface)
        second, other = _split(candidate, row.surface)
        splits["baseline"] += first
        splits["candidate"] += second
        splits["baseline_partial"] += first and status == "partial"
        splits["candidate_partial"] += second and other == "partial"
        splits["introduced"] += second and not first
        splits["removed"] += first and not second
    n = report["derivation"]["total"]
    report["derivation_splits"] = dict(
        total=n, introduced=splits["introduced"], removed=splits["removed"],
        delta=_rate(splits["introduced"] - splits["removed"], n),
        **{arm: dict(count=splits[arm], rate=_rate(splits[arm], n),
                     partial=splits[arm + "_partial"],
                     partial_rate=_rate(splits[arm + "_partial"], n)) for arm in ("baseline", "candidate")})
    return report
