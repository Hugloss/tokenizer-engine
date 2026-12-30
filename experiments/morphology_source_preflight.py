"""Offline morphology source shape and lexical overlap diagnostics.

The caller supplies separately reviewed, hash-pinned originals. This module
does not fetch data, authorize use, score models or declare a gold holdout.
It emits counts and digests only, not lexical records or prediction inputs.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
import re
import unicodedata

_MAX_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True)
class Original:
    raw: bytes = field(repr=False)
    expected_sha256: str

    def rows(self, width):
        # Recheck at the point of use; even a frozen dataclass is not a trust boundary.
        if (type(self.raw) is not bytes or not 0 < len(self.raw) <= _MAX_BYTES
                or type(self.expected_sha256) is not str
                or re.fullmatch(r"[0-9a-f]{64}", self.expected_sha256) is None
                or sha256(self.raw).hexdigest() != self.expected_sha256):
            raise ValueError("reviewed original byte pin required")
        try:
            rows = tuple(tuple(line.split("\t")) for line in self.raw.decode("utf-8").splitlines())
        except UnicodeDecodeError:
            rows = None
        if not rows or any(len(row) != width or not all(row) for row in rows):
            raise ValueError("unexpected source TSV layout")
        return rows


def _norm(word):
    # Conservative diagnostic grouping, not a linguistic normalization or an
    # inference that case variants are the same lexeme.
    return unicodedata.normalize("NFC", word).casefold()


def _edges(rows):
    return {(_norm(row[0]), _norm(row[1])) for row in rows}


def _summary(rows):
    return {"physical_rows": len(rows), "unique_rows": len(set(rows)),
            "fields": len(rows[0])}


def _family_components(edges):
    # Connected components over observed form/base and derivation edges;
    # neither true root identity nor overlap against earlier cohorts is proved.
    parent = {}
    sizes = {}

    def find(node):
        if node not in parent:
            parent[node] = node
            sizes[node] = 1
        while node != parent[node]:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for left, right in edges:
        a, b = find(left), find(right)
        if a == b:
            continue
        if sizes[a] < sizes[b]:
            a, b = b, a
        parent[b] = a
        sizes[a] += sizes.pop(b)
    groups = defaultdict(list)
    for node in parent:
        groups[find(node)].append(node)
    return tuple(sorted(tuple(sorted(nodes)) for nodes in groups.values()))


def _family_summary(edges):
    components = _family_components(edges)
    sizes = [len(nodes) for nodes in components]
    return {"nodes": sum(sizes), "components": len(sizes),
            "largest_components": sorted(sizes, reverse=True)[:10]}


def _source_rows(inflections, derivations, supplemental):
    sources = (inflections, derivations) + (() if supplemental is None else (supplemental,))
    if any(type(source) is not Original for source in sources):
        raise ValueError("pinned source inputs required")
    inf = inflections.rows(3)
    der = derivations.rows(6)
    if any(row[5] not in ("prefix", "suffix") for row in der):
        raise ValueError("unsupported derivation relation kind")
    return inf, der, None if supplemental is None else supplemental.rows(4)


def source_preflight(*, inflections: Original, derivations: Original,
                     supplemental: Original | None = None):
    """Report source layout and possible overlap before cohort admission.

    Inflection rows have lemma/form/tag, MorphyNet-style rows have base,
    derived form, source POS, target POS, affix, and type. The optional
    four-column UniMorph derivation view is a separate unselected reference.
    These exact layouts describe the reviewed editions, not a generic TSV API.
    """
    inf, der, sup = _source_rows(inflections, derivations, supplemental)
    # Keep duplicate and ambiguous denominators explicit. Do not select only
    # easy examples or choose a gold reading using a model.
    by_form = defaultdict(set)
    for lemma, form, tags in inf:
        by_form[form].add((lemma, tags))
    by_target = defaultdict(set)
    for base, target, *relation in der:
        by_target[_norm(target)].add((_norm(base), *relation))
    inf_edges, der_edges = _edges(inf), _edges(der)
    report = {
        "evidence_class": "source-preflight",
        "scoring_performed": False,
        "holdout_verified": False,
        "inflection": {**_summary(inf), "forms": len(by_form),
                       "lemmas": len({row[0] for row in inf}),
                       "single_annotation_surfaces": sum(len(values) == 1 for values in by_form.values()),
                       "ambiguous_surfaces": sum(len(values) > 1 for values in by_form.values()),
                       "multiple_lemma_surfaces": sum(len({lemma for lemma, _ in values}) > 1
                                                      for values in by_form.values())},
        "derivation": {**_summary(der), "normalized_targets": len(by_target),
                       "single_relation_targets": sum(len(values) == 1 for values in by_target.values()),
                       "multiple_relation_targets": sum(len(values) > 1 for values in by_target.values()),
                       "affix_types": dict(sorted(Counter(row[5] for row in der).items()))},
    }
    edges = inf_edges | der_edges
    if sup is not None:
        supplemental_edges = _edges(sup)
        report["supplemental"] = _summary(sup)
        report["derivation_overlap"] = {
            "selected_pairs": len(der_edges),
            "supplemental_pairs": len(supplemental_edges),
            "shared_pairs": len(der_edges & supplemental_edges),
            "selected_only": len(der_edges - supplemental_edges),
            "supplemental_only": len(supplemental_edges - der_edges),
        }
        edges |= supplemental_edges
    report["lexical_family_diagnostic"] = _family_summary(edges)
    return report
