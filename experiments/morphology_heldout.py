"""Frozen publisher-reference morphology holdout, separate from development.

Select source-labelled cases and confusable distinct-lexeme pairs using only
declared source mappings and observed family graph, before constructing
analyzers. A source label is a reference annotation, not independent human
re-adjudication. No training, per-row output, default change or promotion.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
import unicodedata

from .morphology_partition import Partition, _digest
from .morphology_source_cases import SourceCaseProposal
from .morphology_source_preflight import _source_rows, _edges, _family_components, _norm
from .morphology_development import TaskQuery, DerivationVeto, UNIFORM_RELATIVE_WEIGHT
from .morphology_eval import evaluate, evaluate_distinct_pairs, Case
from .saol_citation_lexicon import CitationLexicon
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer
from tokenizer_engine.compounds import CompoundTokenizer


def _lexical(word):
    return word.isalpha() and unicodedata.is_normalized("NFC", word)


def _identity(case):
    return (case.surface, case.kind, case.base, case.features)


def _select_pairs(cases, families, poses):
    """Select actual source-labelled forms, not invented negatives.

    Two strata: edit-distance-one nonidentical forms (delete/insert/
    substitute) and shared three-character prefix, length delta <= 2.
    Require different source lemma and different observed family, same
    source POS. Prioritize closer pairs; at most one pair per family so
    a productive paradigm cannot dominate the error denominator.
    """
    lookup = {_norm(c.surface): c for c in cases}
    deletes = defaultdict(list)
    prefixes = defaultdict(list)
    for word in sorted(lookup):
        if len(word) < 4:
            continue
        for key in {word[:i] + word[i+1:] for i in range(len(word))}:
            deletes[key].append(word)
        prefixes[word[:3]].append(word)
    candidates = {}
    def add(a, b, priority):
        if a == b:
            return
        left, right = lookup[a], lookup[b]
        if (families[a] == families[b] or _norm(left.base) == _norm(right.base)
                or poses[a] != poses[b]):
            return
        key = tuple(sorted((a, b)))
        candidates[key] = min(priority, candidates.get(key, priority))
    for key, words in deletes.items():
        for i, a in enumerate(words):
            if key in lookup:
                add(a, key, 0)
            for b in words[i+1:]:
                # Both delete to the same spelling at potentially different
                # positions; only one differing position is a substitution.
                if len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1:
                    add(a, b, 0)
    for words in prefixes.values():
        for i, a in enumerate(words):
            for b in words[i+1:]:
                if abs(len(a)-len(b)) <= 2:
                    add(a, b, 1)
    used = set()
    selected = []
    strata = Counter()
    pair_strata = []
    for (a, b), priority in sorted(candidates.items(), key=lambda item: (item[1], _digest(item[0]))):
        if families[a] in used or families[b] in used:
            continue
        used.update((families[a], families[b]))
        selected.append((lookup[a].surface, lookup[b].surface))
        name = "edit_one" if priority == 0 else "shared_prefix"
        strata[name] += 1
        pair_strata.append(name)
    return tuple(selected), tuple(pair_strata), {"candidate_pairs": len(candidates),
                              "selected_pairs": len(selected), "families": len(used),
                              "strata": dict(sorted(strata.items()))}


@dataclass(frozen=True)
class Heldout:
    inflections: tuple = field(repr=False)
    derivations: tuple = field(repr=False)
    pairs: tuple = field(repr=False)
    pair_strata: tuple = field(repr=False)
    _report_json: str = field(repr=False)

    def report(self):
        return json.loads(self._report_json)


def freeze_heldout(partition, proposal, *, inflections, derivations):
    """Source-only label/identity review: no analyzer or citation inputs.

    This does not claim the source labels were re-adjudicated by experts.
    Preserve the denominator from the source proposals except nonalphabetic
    or non-NFC lexical units; their disposition is visible. Distinct-pair
    identity uses independently supplied source lemma labels, not predicted
    stem similarity. Selection is deterministic and model-blind.
    """
    if type(partition) is not Partition or type(proposal) is not SourceCaseProposal:
        raise ValueError("reviewed private source partition and proposal required")
    inf, der, _ = _source_rows(inflections, derivations, None)
    if (proposal.report()["source_pins"] != partition.report()["source_pins"]
            or inflections.expected_sha256 != partition.report()["source_pins"]["inflections"]
            or derivations.expected_sha256 != partition.report()["source_pins"]["derivations"]):
        raise ValueError("source identities differ")
    families = {word: i for i, family in enumerate(_family_components(_edges(inf) | _edges(der)))
                for word in family}
    # Independent row alignment check against unprojected publisher labels;
    # ensure selected bases/affix/POS correspond to exact source records.
    raw_inf = defaultdict(set)
    raw_der = defaultdict(set)
    for base, surface, bundle in inf:
        raw_inf[surface].add((base, bundle))
    for base, surface, bp, tp, affix, kind in der:
        raw_der[surface].add((base, bp, tp, affix, kind))
    counts = {}
    accepted = {}
    poses = {}
    for kind in ("inflection", "derivation"):
        cases = proposal.proposed_cases(partition, arm="heldout", kind=kind)
        subset = []
        disposition = Counter()
        dimensions = Counter()
        for case in cases:
            if type(case) is not Case:
                raise ValueError("invalid candidate object")
            if not _lexical(case.surface) or not _lexical(case.base):
                disposition["invalid_lexical_unit"] += 1
                continue
            if (partition.partition_of(case.surface) != "heldout"
                    or partition.partition_of(case.base) != "heldout"
                    or families[_norm(case.surface)] != families[_norm(case.base)]):
                raise ValueError("source family mismatch")
            if kind == "inflection":
                rows = raw_inf[case.surface]
                pos = {bundle.split(";")[0] for base, bundle in rows if base == case.base}
                if len(pos) != 1 or any(base != case.base for base, _ in rows):
                    raise ValueError("unresolved source lemma or POS")
                p = next(iter(pos))
                if p not in {"N", "V", "ADJ"}:
                    raise ValueError("unexpected source POS")
                # Reconcile the projected features against literal tag values
                # without consulting the production rule set or proposal converter.
                maps = {"number": {"SG": "singular", "PL": "plural"},
                        "definiteness": {"DEF": "definite", "INDF": "indefinite"},
                        "tense": {"PRS": "present", "PST": "past"},
                        "degree": {"POS": "positive", "CMPR": "comparative", "SPRL": "superlative"}}
                thematic = {"N": {"number", "definiteness"}, "V": {"tense"}, "ADJ": {"degree"}}
                expected = dict(case.features)
                if set(expected) != thematic[p]:
                    raise ValueError("projected source feature dimension differs")
                for _, bundle in rows:
                    tags = set(bundle.split(";"))
                    for dimension, expected_value in expected.items():
                        actual = {v for k, v in maps[dimension].items() if k in tags}
                        if actual != {expected_value}:
                            raise ValueError("source feature alignment differs")
                poses[_norm(case.surface)] = p
                dimensions[p] += 1
            else:
                rows = raw_der[case.surface]
                suffix = dict(case.features).get("derivational_suffix")
                if (not suffix or any(base != case.base or affix != suffix or k != "suffix"
                                      for base, _, _, affix, k in rows)):
                    raise ValueError("source derivation label alignment differs")
                dimensions["literal_suffix" if case.surface.endswith(suffix) else "nonliteral_suffix"] += 1
            disposition["admitted_source_reference"] += 1
            subset.append(case)
        accepted[kind] = tuple(subset)
        counts[kind] = {"proposed": len(cases), "dispositions": dict(disposition),
                        "label_strata": dict(dimensions)}
    pairs, pair_strata, pairs_info = _select_pairs(accepted["inflection"], families, poses)
    report = {
        "evidence_class": "publisher-reference-heldout-freeze-v1",
        "source_pins": partition.report()["source_pins"],
        "partition_sha256": partition.report()["partition_sha256"],
        "proposal_sha256": proposal.report()["proposal_sha256"],
        "label_review": "literal source identity and feature alignment; conflict-free source projections",
        "expert_reannotation": False, "absolute_historical_independence": False,
        "scoring_performed": False, "counts": counts, "distinct_pairs": pairs_info,
        "cohort_sha256": _digest([[_identity(c) for c in accepted["inflection"]],
                                  [_identity(c) for c in accepted["derivation"]], list(zip(pairs, pair_strata))]),
        "protocol": {"profiles": ["bounded", "productive"], "task_queries": True,
                     "compound_uniform_relative_weight": UNIFORM_RELATIVE_WEIGHT,
                     "candidate": "unique derivation-query veto",
                     "max_split_increase": 0.0, "training_performed": False},
    }
    return Heldout(accepted["inflection"], accepted["derivation"], pairs, pair_strata,
                   json.dumps(report, sort_keys=True))


def score_frozen_heldout(cohort, *, expected_freeze, citation):
    """One precommitted comparison, no selection from predictions."""
    if type(cohort) is not Heldout or type(citation) is not CitationLexicon:
        raise ValueError("frozen holdout and verified citation projection required")
    report = cohort.report()
    if (report != expected_freeze
            or report["cohort_sha256"] != _digest([[_identity(c) for c in cohort.inflections],
                                                   [_identity(c) for c in cohort.derivations], list(zip(cohort.pairs, cohort.pair_strata))])
            or not cohort.inflections or not cohort.derivations or not cohort.pairs
            or len(cohort.pairs) != len(cohort.pair_strata)):
        raise ValueError("cohort differs from pre-inference freeze or has an empty denominator")
    baseline = CompoundTokenizer({word: UNIFORM_RELATIVE_WEIGHT for word in citation.entries
                                  if 2 <= len(word) <= 128})
    results = {}
    for profile in report["protocol"]["profiles"]:
        analyzer = MorphologyAnalyzer(citation.entries, rule_profile=profile)
        c7 = TaskQuery(analyzer, "inflection")
        c8 = TaskQuery(analyzer, "derivation")
        candidate = DerivationVeto(baseline, c8)
        first = evaluate(cohort.inflections, cohort.pairs, analyzer=c7,
                         baseline=baseline, candidate=candidate)
        second = evaluate(cohort.derivations, (), analyzer=c8,
                          baseline=baseline, candidate=candidate)
        strata = {name: evaluate_distinct_pairs(tuple(pair for pair, label in zip(cohort.pairs, cohort.pair_strata) if label == name), analyzer=c7)
                  for name in ("edit_one", "shared_prefix")}
        results[profile] = {"c7": first["inflection"], "distinct_pairs": first["distinct_pairs"],
                            "distinct_pair_strata": strata,
                            "c8": second["derivation"], "derivation_splits": second["derivation_splits"],
                            "split_guard_passed": second["derivation_splits"]["delta"] <= report["protocol"]["max_split_increase"]}
    return {"evidence_class": "publisher-reference-heldout-score-v1", "freeze": report,
            "citation": citation.report(), "results": results, "heldout_scored": True,
            "promotion_authorized": False, "training_performed": False,
            "known_base": {"c7": sum(c.base in citation.entries for c in cohort.inflections),
                           "c8": sum(c.base in citation.entries for c in cohort.derivations)},
            "known_surface": {"c7": sum(c.surface in citation.entries for c in cohort.inflections),
                              "c8": sum(c.surface in citation.entries for c in cohort.derivations)}}
