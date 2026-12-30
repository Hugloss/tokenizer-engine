"""Conservative exact-blob authored exposure screen, NOT complete history.

Inventory all explicitly pinned Python and Markdown source files without
executing them. Never publish the words, per-word digests or file contents.
Historical deleted/private data, generated examples and unreachable revisions
remain separate gaps; a full current-tree scan is not proof of no exposure.
"""
import ast
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha1
import json
import re
from .morphology_partition import Partition, _digest, propose_family_partition
from .morphology_source_preflight import _norm

_TOKEN = re.compile(r"[^\W\d_]+", re.UNICODE)


@dataclass(frozen=True)
class ExposureAudit:
    words: frozenset = field(repr=False)
    _report_json: str = field(repr=False)

    def report(self):
        return json.loads(self._report_json)


def _words(text):
    return {_norm(value) for value in _TOKEN.findall(text) if value.isalpha()}


def authored_exposure(*, files, pins, commit, prior_words):
    """Match every provided file to the caller-pinned exact tree inventory.

    All Python and Markdown under the declared selection must be provided.
    Pin verification establishes exact bytes, not a provenance claim that
    the caller-supplied manifest is the entire reachable Git history.
    """
    if (type(commit) is not str or re.fullmatch(r"[0-9a-f]{40}", commit) is None
            or type(files) is not dict or type(pins) is not dict
            or not pins or set(files) != set(pins)
            or type(prior_words) not in (tuple, list) or not prior_words
            or any(type(w) is not str or not w.strip() for w in prior_words)):
        raise ValueError("complete pinned source inventory and prior words required")
    vocabulary = {_norm(w) for w in prior_words}
    counts = Counter()
    ast_failures = []
    for path in sorted(pins):
        if (type(path) is not str or not re.fullmatch(r"(?:tests|experiments|src|docs)/[^\\]+\.(?:py|md)", path)
                or ".." in path.split("/")):
            raise ValueError("unsupported authored source path")
        raw, expected = files[path], pins[path]
        if (type(raw) is not bytes or type(expected) is not tuple or len(expected) != 2
                or type(expected[0]) is not str or type(expected[1]) is not int
                or len(raw) != expected[1]
                or sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() != expected[0]):
            raise ValueError("authored source Git blob/length mismatch")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("non-UTF-8 authored source requires separate review") from None
        vocabulary.update(_words(text))
        suffix = path.rsplit(".", 1)[1]
        counts[suffix] += 1
        counts["bytes"] += len(raw)
        if suffix == "py":
            try:
                parsed = ast.parse(text)
            except (SyntaxError, ValueError):
                ast_failures.append(path)
                continue
            for node in ast.walk(parsed):
                if isinstance(node, ast.Constant) and type(node.value) is str:
                    vocabulary.update(_words(node.value))
    report = {"evidence_class": "exact-current-authored-source-exposure-v1",
              "commit": commit, "counts": dict(counts), "ast_parse_failure_paths": ast_failures,
              "inventory_sha256": _digest(sorted((path, *pins[path]) for path in pins)),
              "exposure_sha256": _digest(sorted(vocabulary)), "exposure_words": len(vocabulary),
              "complete_historical_exposure": False, "source_execution_performed": False,
              "publisher_dataset_rows_used": False}
    return ExposureAudit(frozenset(vocabulary), json.dumps(report, sort_keys=True))


def narrow_proposed_partition(original, *, inflections, derivations, audit):
    """Exclude additional exposed families without moving any arm to another."""
    if type(original) is not Partition or type(audit) is not ExposureAudit:
        raise ValueError("original frozen partition and exposure audit required")
    previous = original.report()
    narrowed = propose_family_partition(
        inflections=inflections, derivations=derivations, supplemental=None,
        exposure_words=tuple(sorted(audit.words)), seed=previous["seed"],
        heldout_percent=previous["heldout_percent"])
    if narrowed.report()["source_pins"] != previous["source_pins"]:
        raise ValueError("partition source pins differ")
    if set(narrowed._members) != set(original._members):
        raise ValueError("source family graph differs")
    transitions = Counter()
    for word, arm in original._members.items():
        new = narrowed._members[word]
        if new not in (arm, "excluded"):
            raise ValueError("an original arm was reassigned or unexcluded")
        transitions[(arm, new)] += 1
    return narrowed, {"original_partition_sha256": previous["partition_sha256"],
                      "narrowed_partition_sha256": narrowed.report()["partition_sha256"],
                      "word_transitions": {old+"->"+new: count for (old, new), count in sorted(transitions.items())},
                      "heldout_verified": False, "scoring_performed": False}
