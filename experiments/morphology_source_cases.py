"""Private, source-only C7/C8 case proposals, not adjudicated gold.

No source acquisition, inference lexicon, model scoring or rights admission.
Use the same mapping for all arms before observing model predictions. The
reviewer must independently review exposures, labels and distinct pairs.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json

from .morphology_partition import Partition, _digest
from .morphology_source_preflight import _norm, _source_rows


@dataclass(frozen=True)
class _Reading:
    surface: str = field(repr=False)
    base: str = field(repr=False)
    pos: tuple[str, ...]
    features: tuple[tuple[str, str], ...]


def _one(tags, choices):
    matches = tags.intersection(choices)
    return next(iter(matches)) if len(matches) == 1 else None


def _inflection(row):
    lemma, form, bundle = row
    if lemma != lemma.strip() or form != form.strip():
        return None, "invalid_outer_whitespace"
    if _norm(lemma) == _norm(form):
        return None, "citation_identity" if lemma == form else "citation_alias"
    items = bundle.split(";")
    tags = set(items)
    if len(tags) != len(items):
        return None, "unsupported_bundle"
    pos = _one(tags, {"N", "V", "ADJ"})
    features = None
    if pos == "N":
        num = _one(tags, {"SG", "PL"})
        definite = _one(tags, {"INDF", "DEF"})
        case = _one(tags, {"NOM", "GEN"})
        if num and definite and case and tags == {"N", num, definite, case}:
            features = (("definiteness", {"INDF": "indefinite", "DEF": "definite"}[definite]),
                        ("number", {"SG": "singular", "PL": "plural"}[num]))
    elif pos == "V":
        tense = _one(tags, {"PRS", "PST"})
        mood = _one(tags, {"IND", "SBJV"})
        voice = _one(tags, {"ACT", "PASS"})
        number = _one(tags, {"SG", "PL"})
        if tense and mood and voice:
            # Finite tense only. Do not silently interpret participles,
            # imperatives, infinitives, or other nonfinite bundles as tense.
            expected = {"V", tense, mood, voice}
            if mood == "IND" and number:
                expected.add(number)
            if tags == expected and (mood == "SBJV" or number):
                features = (("tense", {"PRS": "present", "PST": "past"}[tense]),)
    elif pos == "ADJ":
        degree = _one(tags, {"POS", "CMPR", "SPRL"})
        number = _one(tags, {"SG", "PL"})
        definite = _one(tags, {"INDF", "DEF"})
        gender = _one(tags, {"MASC", "MASC+FEM", "NEUT"})
        if degree and number and definite:
            expected = {"ADJ", degree, number, definite}
            if gender:
                expected.add(gender)
            if tags == expected:
                features = (("degree", {"POS": "positive", "CMPR": "comparative",
                                        "SPRL": "superlative"}[degree]),)
    if features is None:
        return None, "unsupported_bundle"
    return _Reading(form, lemma, (pos,), features), None


def _derivation(row):
    base, target, base_pos, target_pos, affix, kind = row
    if base != base.strip() or target != target.strip():
        return None, "invalid_outer_whitespace"
    if kind != "suffix":
        return None, "prefix_out_of_scope"
    if _norm(base) == _norm(target):
        return None, "identity_edge"
    if not affix.isalpha():
        return None, "unsupported_affix"
    # Preserve out-of-inventory and nonliteral suffix labels as evidence.
    # Do not gate on whether the analyzer implements this suffix or POS.
    return _Reading(target, base, (base_pos, target_pos),
                    (("derivational_suffix", affix),)), None


def _project(rows, convert):
    grouped = defaultdict(set)
    physical = Counter()
    for row in rows:
        key = _norm(row[1])
        grouped[key].add(row)
        physical[key] += 1
    selected = {}
    counts = Counter()
    discarded_rows = Counter()
    collapsed = 0
    for key, group in sorted(grouped.items()):
        readings = set()
        excluded = set()
        for row in group:
            case, reason = convert(row)
            if reason is None:
                readings.add(case)
            else:
                excluded.add(reason)
        # No canonicalization of the original labels: spelling variants
        # and different POS readings cannot be collapsed by casefolding.
        if len({row[1] for row in group}) != 1:
            reason = "surface_alias"
        elif not readings:
            reason = next(iter(excluded)) if len(excluded) == 1 else "mixed_exclusions"
        elif excluded or len(readings) != 1:
            reason = "unresolved_readings"
        else:
            reason = "proposed"
            selected[key] = next(iter(readings))
            collapsed += len(group) - 1
        counts[reason] += 1
        discarded_rows[reason] += physical[key]
    return selected, {
        "physical_rows": len(rows),
        "unique_rows": len(set(rows)),
        "normalized_surfaces": len(grouped),
        "surfaces_by_disposition": dict(sorted(counts.items())),
        "rows_by_surface_disposition": dict(sorted(discarded_rows.items())),
        "projected_equivalent_unique_rows_collapsed": collapsed,
    }


@dataclass(frozen=True)
class SourceCaseProposal:
    """Private candidates; the public-facing report is aggregate only."""
    _inflections: tuple = field(repr=False)
    _derivations: tuple = field(repr=False)
    _report_json: str = field(repr=False)

    def report(self):
        return json.loads(self._report_json)

    def proposed_cases(self, partition, *, arm, kind):
        """Return one task/arm as existing Case values, never a gold admission.

        In particular, do not mix the two tasks' cohorts: a derivation
        target may also appear as a distinct inflection reading.
        """
        from .morphology_eval import Case
        if type(partition) is not Partition or arm not in ("development", "heldout"):
            raise ValueError("explicit proposed family partition and arm required")
        if kind not in ("inflection", "derivation"):
            raise ValueError("explicit morphology task required")
        if partition.report()["source_pins"] != self.report()["source_pins"]:
            raise ValueError("partition and case source pins differ")
        readings = self._inflections if kind == "inflection" else self._derivations
        result = []
        for reading in readings:
            base_arm = partition.partition_of(reading.base)
            surface_arm = partition.partition_of(reading.surface)
            if base_arm != surface_arm or base_arm not in ("development", "heldout", "excluded"):
                raise ValueError("incomplete or inconsistent family partition")
            if surface_arm == arm:
                result.append(Case(reading.surface, kind, reading.base, reading.features))
        return tuple(result)


def propose_source_cases(*, inflections, derivations):
    """Project reviewed primary-source schemas using a fixed task map.

    Dict keys are normalized only to detect alias/conflict, not to change
    the exact original word. Every surface and row has a disposition.
    """
    inf, der, _ = _source_rows(inflections, derivations, None)
    projected_inf, inf_report = _project(inf, _inflection)
    projected_der, der_report = _project(der, _derivation)
    pins = {"inflections": inflections.expected_sha256,
            "derivations": derivations.expected_sha256, "supplemental": None}
    report = {
        "evidence_class": "source-case-proposal-v1",
        "scoring_performed": False, "holdout_verified": False,
        "source_pins": pins, "inflection": inf_report, "derivation": der_report,
        "cross_task_proposed_surface_overlap": len(projected_inf.keys() & projected_der.keys()),
        "proposal_sha256": _digest({
            "schema": "source-case-proposal-v1", "source_pins": pins,
            "inflection": [(r.surface, r.base, r.pos, r.features) for r in projected_inf.values()],
            "derivation": [(r.surface, r.base, r.pos, r.features) for r in projected_der.values()],
        }),
    }
    return SourceCaseProposal(tuple(projected_inf.values()), tuple(projected_der.values()),
                              json.dumps(report, sort_keys=True))
