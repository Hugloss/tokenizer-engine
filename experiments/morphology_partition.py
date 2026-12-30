"""Private, deterministic *proposed* family partition, prior to gold admission.

This is not a source permission, a receipt, a complete exposure inventory,
or a gold cohort. Run with fictional inputs until the owner gate is met.
Do not publish the member map: only the aggregate report is suitable for
review (and only after separately approving the output scope).
"""
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
import json
from types import MappingProxyType

from .morphology_source_preflight import _edges, _family_components, _norm, _source_rows


def _digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Partition:
    """Private membership; query an input word without guessing unknowns."""
    _members: MappingProxyType = field(repr=False)
    _report_json: str = field(repr=False)

    def partition_of(self, word):
        if type(word) is not str or not word.strip():
            raise ValueError("nonempty word required")
        return self._members.get(_norm(word))

    def report(self):
        return json.loads(self._report_json)


def propose_family_partition(*, inflections, derivations, supplemental,
                             exposure_words, seed, heldout_percent):
    """Keep every connected observed source family in one arm.

    Exposure words must be explicitly supplied from a separate reviewed prior
    development inventory; an empty tuple is a declaration, not proof of no
    prior exposure. Any matching family is assigned to ``excluded`` rather
    than held out. Unmatched exposure words and all partition denominators
    stay visible. The unselected companion contributes grouping edges only.
    No training lexicon, labels, cases or predictions are constructed here.
    """
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("unsigned 64-bit partition seed required")
    if type(heldout_percent) is not int or not 1 <= heldout_percent <= 99:
        raise ValueError("heldout_percent must be an integer from 1 to 99")
    if type(exposure_words) not in (list, tuple) or len(exposure_words) > 1_000_000:
        raise ValueError("explicit bounded exposure inventory required")
    if any(type(word) is not str or not word.strip() for word in exposure_words):
        raise ValueError("invalid exposure inventory word")
    exposed = frozenset(_norm(word) for word in exposure_words)
    inf, der, sup = _source_rows(inflections, derivations, supplemental)
    edges = _edges(inf) | _edges(der)
    if sup is not None:
        edges |= _edges(sup)
    members = {}
    counts = Counter()
    identities = []
    for family in _family_components(edges):
        identity = _digest(family)
        if exposed.intersection(family):
            arm = "excluded"
        else:
            # Exact stable comparison in a 256-bit space; no PRNG or row-order dependence.
            draw = int(_digest(["morphology-family-partition-v1", seed, identity]), 16)
            arm = "heldout" if draw * 100 < heldout_percent * 2**256 else "development"
        counts[arm] += 1
        members.update((word, arm) for word in family)
        identities.append((identity, arm))
    arms = ("development", "heldout", "excluded")
    word_counts = Counter(members.values())
    row_counts = {}
    for name, rows in (("inflection", inf), ("derivation", der), ("supplemental", sup)):
        if rows is None:
            continue
        physical = Counter(members[_norm(row[1])] for row in rows)
        unique = Counter(members[_norm(row[1])] for row in set(rows))
        row_counts[name] = {arm: {"physical_rows": physical[arm],
                                  "unique_rows": unique[arm]} for arm in arms}
    pins = {"inflections": inflections.expected_sha256,
            "derivations": derivations.expected_sha256,
            "supplemental": None if supplemental is None else supplemental.expected_sha256}
    exposure_digest = _digest(sorted(exposed))
    commitment = _digest({"format": "morphology-family-partition-v1", "source_pins": pins,
                          "exposure_sha256": exposure_digest, "seed": seed,
                          "heldout_percent": heldout_percent,
                          "assignments": sorted(identities)})
    report = {"evidence_class": "proposed-family-partition", "holdout_verified": False,
              "scoring_performed": False, "source_pins": pins,
              "seed": seed, "heldout_percent": heldout_percent,
              "partition_sha256": commitment, "exposure_sha256": exposure_digest,
              "exposure_normalized_words": len(exposed),
              "exposure_matched_words": len(exposed.intersection(members)),
              "exposure_unmatched_words": len(exposed.difference(members)),
              "families": {arm: counts[arm] for arm in arms},
              "words": {arm: word_counts[arm] for arm in arms},
              "rows": row_counts,
              "both_primary_sources_have_heldout_rows": all(
                  row_counts[name]["heldout"]["unique_rows"] > 0
                  for name in ("inflection", "derivation"))}
    return Partition(MappingProxyType(members), json.dumps(report, sort_keys=True))
