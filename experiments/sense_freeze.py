"""Private, source-neutral freeze gate for issue #162; no downloader or gold claim.

Source and exposure review identities are caller-supplied commitments, not
proof of rights, independent annotation, or exhaustive historical exposure.
Only the authored receipt path is exercised here.
"""
from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
import math
from pathlib import Path
import re
import unicodedata

from tokenizer_engine.contract import _check_name, fingerprint_config
from tokenizer_engine.occurrences import find_occurrences
from tokenizer_engine.sense_id_eval import SenseIdCase

from .audit_sense_receipt import audit
from .sense_receipt import PROTOCOL, _digest, authored_receipt

FORMAT = "sense-id-cohort-freeze/1"
PRE_REGISTRATION = "docs/SENSE_ID_COHORT_FREEZE_V1.md"
EVALUATION = "docs/SENSE_ID_EVALUATION_PROTOCOL.md"


def _hash(value):
    if type(value) is not str or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise ValueError("expected a SHA-256 pin")
    return value


def _names(values):
    if isinstance(values, (str, bytes)):
        raise ValueError("expected identity collection")
    return frozenset(_check_name(v, "identity") for v in values)


def _surface(value):
    return unicodedata.normalize("NFC", unicodedata.normalize(
        "NFC", _check_name(value, "surface")).casefold())


@dataclass(frozen=True)
class PriorExposure:
    """Reviewed canonical IDs and full-document digests, outside Git."""
    document_ids: frozenset = field(repr=False)
    document_sha256: frozenset = field(repr=False)
    surfaces: frozenset = field(repr=False)
    sense_ids: frozenset = field(repr=False)

    def __post_init__(self):
        object.__setattr__(self, "document_ids", _names(self.document_ids))
        object.__setattr__(self, "document_sha256", frozenset(
            _hash(v) for v in _names(self.document_sha256)))
        object.__setattr__(self, "surfaces", frozenset(
            _surface(v) for v in _names(self.surfaces)))
        object.__setattr__(self, "sense_ids", _names(self.sense_ids))
        if not all((self.document_ids, self.document_sha256, self.surfaces, self.sense_ids)):
            raise ValueError("missing prior exposure axis")

    @property
    def digest(self):
        return _digest({k: sorted(getattr(self, k)) for k in (
            "document_ids", "document_sha256", "surfaces", "sense_ids")})


def _protocols():
    root = Path(__file__).resolve().parents[1]
    return {p: sha256((root / p).read_bytes()).hexdigest()
            for p in (PROTOCOL, PRE_REGISTRATION, EVALUATION)}


def _prepare(cases, inventory, document_ids, prior, *, source_review_sha256,
             exposure_review_sha256, commit, configuration):
    if not isinstance(prior, PriorExposure):
        raise TypeError("expected PriorExposure")
    _hash(source_review_sha256)
    _hash(exposure_review_sha256)
    if type(commit) is not str or re.fullmatch(r"[a-f0-9]{40}", commit) is None:
        raise ValueError("full producer commit required")
    configuration = dict(configuration)
    for k, v in configuration.items():
        _check_name(k, "configuration key")
        if type(v) not in (str, int, float, bool) or (
                type(v) is float and not math.isfinite(v)):
            raise ValueError("expected finite scalar configuration")
    cases = tuple(cases)
    if isinstance(document_ids, (str, bytes)):
        raise ValueError("expected document ID sequence")
    document_ids = tuple(_check_name(v, "document ID") for v in document_ids)
    if not cases or len(cases) != len(document_ids):
        raise ValueError("missing cases or document alignment")
    allowed = {_check_name(s, "inventory surface"): sorted(_names(ids))
               for s, ids in inventory.items()}
    if not allowed or any(not ids for ids in allowed.values()):
        raise ValueError("empty sense inventory")
    documents, by_digest, spans, canonical = {}, {}, set(), {}
    frozen_rows = []
    surfaces, senses = set(), set()
    for s, ids in allowed.items():
        key = _surface(s)
        if key in canonical and canonical[key] != ids:
            raise ValueError("conflicting normalized inventory")
        canonical[key] = ids
        surfaces.add(key)
        senses.update(ids)
    if surfaces & prior.surfaces or senses & prior.sense_ids:
        raise ValueError("surface or inventory sense exposure overlap")
    codes = {label: n for n, label in enumerate(sorted(senses))}
    used = set()
    for case_index, (case, document) in enumerate(zip(cases, document_ids, strict=True)):
        if not isinstance(case, SenseIdCase):
            raise TypeError("expected SenseIdCase")
        if case.surface not in allowed or not set(case.gold) <= set(allowed[case.surface]):
            raise ValueError("gold outside sense inventory")
        used.add(case.surface)
        digest = sha256(case.text.encode("utf-8")).hexdigest()
        if document in prior.document_ids or digest in prior.document_sha256:
            raise ValueError("document exposure overlap")
        if (document in documents and documents[document] != digest
                or digest in by_digest and by_digest[digest] != document):
            raise ValueError("inconsistent document identity")
        documents[document] = digest
        by_digest[digest] = document
        occurrences = find_occurrences(case.text, case.surface)
        if len(occurrences) != len(case.gold):
            raise ValueError("gold occurrence alignment")
        for occurrence, gold in zip(occurrences, case.gold, strict=True):
            span = (digest, occurrence.start, occurrence.end)
            if span in spans:
                raise ValueError("repeated occurrence")
            spans.add(span)
            frozen_rows.append(dict(case=case_index, index=occurrence.index,
                surface=_digest(case.surface),
                span=_digest([case.text, occurrence.start, occurrence.end]),
                gold=codes[gold]))
    if used != allowed.keys():
        raise ValueError("inventory must cover exactly cohort surfaces")
    freeze = dict(
        format=FORMAT, evidence_class="caller-supplied-preflight",
        source_review_sha256=source_review_sha256,
        exposure_review_sha256=exposure_review_sha256,
        prior_exposure_sha256=prior.digest,
        protocols=_protocols(), producer_commit=commit,
        configuration_sha256=fingerprint_config(configuration),
        budget=dict(cores=2, threads=2, seeds=[], fitting=False),
        scoring="exact-sense-id",
        cohort_sha256=_digest([[c.text, c.surface, c.gold] for c in cases]),
        inventory_sha256=_digest(allowed),
        coded_inventory_sha256=_digest({_digest(k): [codes[v] for v in vs]
                                       for k, vs in allowed.items()}),
        ordered_gold_rows_sha256=_digest(frozen_rows),
        document_assignment_sha256=_digest(list(zip(document_ids, (
            documents[d] for d in document_ids)))),
        counts=dict(cases=len(cases), documents=len(documents),
                    occurrences=len(spans), surfaces=len(surfaces), senses=len(senses)),
        supplied_overlap=dict(documents=0, surfaces=0, senses=0),
        source_authorization_verified=False, historical_exposure_complete=False)
    return cases, allowed, configuration, freeze


def prepare_freeze(cases, inventory, document_ids, prior, **settings):
    """Build the private pre-inference commitment; return only digests/counts."""
    return _prepare(cases, inventory, document_ids, prior, **settings)[-1]


def freeze_sha256(freeze):
    return _digest(freeze)


def run_frozen_authored(cases, inventory, document_ids, prior, predict, *,
                        freeze, trusted_freeze_sha256, created_utc, **settings):
    """Rebuild the separately registered freeze before invoking any callback."""
    _hash(trusted_freeze_sha256)
    if type(created_utc) is not str or re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?Z",
            created_utc) is None:
        raise ValueError("UTC timestamp ending in Z required")
    datetime.fromisoformat(created_utc)
    if freeze_sha256(freeze) != trusted_freeze_sha256:
        raise ValueError("untrusted cohort freeze")
    cases, allowed, configuration, rebuilt = _prepare(
        cases, inventory, document_ids, prior, **settings)
    if freeze_sha256(rebuilt) != trusted_freeze_sha256:
        raise ValueError("changed preregistered inputs")
    receipt = authored_receipt(cases, allowed, predict, configuration=configuration,
                                commit=settings["commit"], created_utc=created_utc)
    _check_binding(rebuilt, receipt)
    return receipt


def _check_binding(freeze, receipt):
    arm, data = receipt["arms"]["producer"], receipt["data"]
    gold_rows = [{k: row[k] for k in ("case", "index", "surface", "span", "gold")}
                 for row in arm["rows"]]
    if (freeze.get("format") != FORMAT
            or freeze.get("source_authorization_verified") is not False
            or freeze.get("historical_exposure_complete") is not False
            or receipt["evidence_class"] != "authored"
            or receipt["promotion_eligible"] is not False
            or receipt["protocol"] != dict(ref=PROTOCOL, sha256=freeze["protocols"][PROTOCOL])
            or receipt["code"]["commit"] != freeze["producer_commit"]
            or _digest(receipt["budget"]) != _digest(freeze["budget"])
            or arm["scoring"] != freeze["scoring"]
            or arm["config_sha256"] != freeze["configuration_sha256"]
            or data["cohort_sha256"] != freeze["cohort_sha256"]
            or data["inventory_sha256"] != freeze["inventory_sha256"]
            or _digest(data["inventory"]) != freeze["coded_inventory_sha256"]
            or _digest(gold_rows) != freeze["ordered_gold_rows_sha256"]
            or arm["metrics"]["total"] != freeze["counts"]["occurrences"]
            or len({r["case"] for r in arm["rows"]}) != freeze["counts"]["cases"]):
        raise ValueError("receipt does not bind to preregistered cohort")


def audit_frozen_authored(freeze, receipt, *, trusted_freeze_sha256, trusted_receipt_sha256):
    """Independently replay arithmetic and bind to the external freeze digest."""
    _hash(trusted_freeze_sha256)
    _hash(trusted_receipt_sha256)
    if freeze_sha256(freeze) != trusted_freeze_sha256:
        raise ValueError("untrusted cohort freeze")
    audit(receipt, trusted_digest=trusted_receipt_sha256)
    _check_binding(freeze, receipt)
