"""Private projection of independently published Swedish stimulus controls.

Sandström & Rosenberg (2026), DOI 10.1007/s11525-026-09462-9, Table 7.
The author-labelled compound, pseudo-compound and orthographic conditions
provide distinct positive/negative controls. Input is a pinned rendering
of the published table, NOT the publisher PDF bytes or a participant file.
Rows and predictions remain private; only aggregate evidence is returned.
"""
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
import html
import json
import re
from .morphology_partition import Partition, _digest
from .morphology_source_preflight import _norm
from .morphology_eval import _top, _rate, evaluate_distinct_pairs

_EXPECTED = {"pseudo": 32, "orthographic": 32, "compound": 64}


@dataclass(frozen=True)
class _Stimulus:
    condition: str
    prime: str = field(repr=False)
    target: str = field(repr=False)
    publisher_struck: bool = False


@dataclass(frozen=True)
class SourceControls:
    _rows: tuple = field(repr=False)
    _report_json: str = field(repr=False)

    def report(self):
        return json.loads(self._report_json)


def _cell(value):
    # The PDF renderer uses both simple HTML and Markdown table cells.
    # Reject unexpected markup rather than silently changing word identity.
    value = html.unescape(re.sub(r"</?(?:em|i|b|strong)>", "", value))
    value = value.strip().strip("*_").strip()
    if "<" in value or ">" in value or not value:
        raise ValueError("unrecognized table cell")
    return value


def published_stimuli(raw, *, expected_sha256):
    if (type(raw) is not bytes or not 0 < len(raw) <= 64 * 1024
            or type(expected_sha256) is not str
            or sha256(raw).hexdigest() != expected_sha256):
        raise ValueError("exact privately retained publisher-rendered source required")
    rows = []
    condition = None
    headings = []
    previous = None
    try:
        for line in raw.decode("utf-8").splitlines():
            number, text = line.split("\t", 1)
            number = int(number)
            if previous is not None and number != previous + 1:
                raise ValueError("noncontiguous rendering")
            previous = number
            if "Pseudo-compound condition" in text:
                condition = "pseudo"
                headings.append(condition)
            elif "Orthographic control condition" in text:
                condition = "orthographic"
                headings.append(condition)
            elif "**Compound condition**" in text:
                condition = "compound"
                headings.append(condition)
            elif condition and "<td>" in text:
                cells = re.findall(r"<td>(.*?)</td>", text)
                if len(cells) != 3:
                    raise ValueError("invalid rendered HTML stimulus row")
                struck = any("<s>" in cell for cell in cells)
                if struck and not all(re.fullmatch(r"<s>[^<>]+</s>", cell) for cell in cells):
                    raise ValueError("inconsistent strikeout in stimulus row")
                prime, unrelated, target = map(_cell, [re.sub(r"</?s>", "", cell) for cell in cells])
                rows.append(_Stimulus(condition, prime, target, struck))
            elif condition and text.startswith("|") and "Related prime" not in text and not re.fullmatch(r"[|\-: ]+", text):
                cells = text.strip("|").split("|")
                if len(cells) != 3:
                    raise ValueError("invalid rendered Markdown stimulus row")
                prime, unrelated, target = map(_cell, cells)
                rows.append(_Stimulus(condition, prime, target))
    except (UnicodeError, ValueError):
        raise ValueError("invalid publisher Table 7 rendering") from None
    if (headings != ["pseudo", "orthographic", "compound"]
            or Counter(row.condition for row in rows) != _EXPECTED
            or len({_norm(row.prime) for row in rows}) != sum(_EXPECTED.values())):
        raise ValueError("published stimulus condition counts or unique primes differ")
    return SourceControls(tuple(rows), json.dumps({
        "evidence_class": "publisher-rendered-stimulus-proposal-v1",
        "rendered_sha256": expected_sha256, "source_counts": _EXPECTED,
        "publisher_struck_rows": sum(row.publisher_struck for row in rows),
        "original_pdf_bytes_verified": False, "participant_records_used": False,
        "scoring_performed": False,
    }, sort_keys=True))


def freeze_external_controls(source, partition, *, exposure_words):
    """Select source-distinct primes, without scoring the primary reserved arm.

    Primes outside the complete primary source graph only; exclude any
    reserved constituent and known exposed surface/constituent. A separate
    strict subset has no constituent in the primary graph. Both are bounded
    by the supplied exposure inventory, not absolute historical independence.
    """
    if type(source) is not SourceControls or type(partition) is not Partition:
        raise ValueError("pinned source and original partition required")
    if type(exposure_words) not in (tuple, list) or not exposure_words:
        raise ValueError("explicit prior exposure inventory required")
    normalized_exposure = {_norm(w) for w in exposure_words}
    rows = []
    strict = []
    dispositions = Counter()
    pm = partition.report()
    for row in source._rows:
        word, target = row.prime, _norm(row.target)
        if row.publisher_struck:
            reason = "publisher_struck"
        elif (not word.isalpha() or not row.target.isalpha()
                or _norm(word) != word or not word.startswith(target) or len(word) == len(target)):
            reason = "alignment_invalid"
        else:
            rest = word[len(target):]
            components = (word, target, rest)
            arms = tuple(partition.partition_of(w) for w in components)
            if normalized_exposure.intersection(components):
                reason = "known_exposure"
            elif "heldout" in arms:
                reason = "reserved_family_overlap"
            elif arms[0] is not None:
                reason = "primary_prime_overlap"
            elif "excluded" in arms:
                reason = "excluded_family_overlap"
            else:
                reason = "selected_strict" if all(arm is None for arm in arms) else "selected_constituent_overlap"
                selected = _Stimulus(row.condition, word, target)
                rows.append(selected)
                if reason == "selected_strict":
                    strict.append(selected)
        dispositions[(row.condition, reason)] += 1
    details = {condition: {reason: val for (key, reason), val in sorted(dispositions.items()) if key == condition}
               for condition in _EXPECTED}
    report = dict(source.report(), evidence_class="frozen-external-source-control-v1",
                  exposure_sha256=_digest(sorted(normalized_exposure)),
                  partition_sha256=pm["partition_sha256"], exposure_inventory_complete=False,
                  source_independent_annotations=True, historical_independence_verified=False,
                  dispositions=details, selected=len(rows), strict_selected=len(strict),
                  cohort_sha256=_digest([(r.condition, r.prime, r.target) for r in rows]),
                  strict_cohort_sha256=_digest([(r.condition, r.prime, r.target) for r in strict]))
    # No raw strings in repr or report; private row sequences are retained.
    return (
        SourceControls(tuple(rows), json.dumps(dict(report, cohort_role="external_prime",
                                                   active_cohort_sha256=report["cohort_sha256"]), sort_keys=True)),
        SourceControls(tuple(strict), json.dumps(dict(report, cohort_role="strict_component_disjoint",
                                                     active_cohort_sha256=report["strict_cohort_sha256"]), sort_keys=True)),
    )


def evaluate_external_controls(cohort, *, inflection_analyzer, derivation_analyzer, baseline, candidate):
    """Paired true-compound preservation and non-compound control diagnostics."""
    if type(cohort) is not SourceControls or cohort.report()["evidence_class"] != "frozen-external-source-control-v1":
        raise ValueError("frozen study controls required")
    commitment = _digest([(r.condition, r.prime, r.target) for r in cohort._rows])
    if cohort.report()["active_cohort_sha256"] != commitment:
        raise ValueError("control cohort differs from freeze")
    report = {}
    pairs = []
    for condition in _EXPECTED:
        counts = Counter()
        for row in cohort._rows:
            if row.condition != condition:
                continue
            counts["total"] += 1
            before, after = _top(baseline, row.prime), _top(candidate, row.prime)
            split_before = len(before.pieces) > 1 and before.status in ("recognized", "partial")
            split_after = len(after.pieces) > 1 and after.status in ("recognized", "partial")
            counts["baseline_splits"] += split_before
            counts["candidate_splits"] += split_after
            counts["introduced_splits"] += split_after and not split_before
            counts["removed_splits"] += split_before and not split_after
            if condition == "compound":
                expected = (len(row.target),)
                first = before.status == "recognized" and before.boundaries == expected
                second = after.status == "recognized" and after.boundaries == expected
                counts["baseline_exact_boundary"] += first
                counts["candidate_exact_boundary"] += second
                counts["lost_exact_boundary"] += first and not second
                counts["gained_exact_boundary"] += second and not first
            else:
                pairs.append((row.prime, row.target))
                model = derivation_analyzer.analyze(row.prime)
                if model.surface != row.prime:
                    raise ValueError("misaligned derivation control")
                counts["unknown_derivation"] += model.unknown
                counts["ambiguous_derivation"] += model.ambiguous
                counts["unique_derivation"] += (not model.unknown and not model.ambiguous
                                                 and model.relations[0].kind == "derivation")
        metric_names = ("total", "baseline_splits", "candidate_splits", "introduced_splits", "removed_splits")
        metric_names += (("baseline_exact_boundary", "candidate_exact_boundary", "lost_exact_boundary",
                          "gained_exact_boundary") if condition == "compound" else
                         ("unknown_derivation", "ambiguous_derivation", "unique_derivation"))
        report[condition] = {key: counts[key] for key in metric_names}
        report[condition]["baseline_split_rate"] = _rate(counts["baseline_splits"], counts["total"])
        report[condition]["candidate_split_rate"] = _rate(counts["candidate_splits"], counts["total"])
    # Author-selected prime and target are different unrelated lexical
    # identities in pseudo-compound/orthographic conditions. C7 score is
    # identity only; no inflection gold or arbitrary random pairs injected.
    report["distinct_lexeme_pairs"] = evaluate_distinct_pairs(pairs, analyzer=inflection_analyzer)
    report["cohort_sha256"] = commitment
    return report
