"""Private SweFN 2.0 sense alignment and historical exposure preflight (#162).

No prediction, score, training, downloader or source-row serialization.
Exact released example records are NOT original corpus document identities.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
import json
import re
import unicodedata
import zipfile

from tokenizer_engine.occurrences import find_occurrences
from tokenizer_engine.sense_id_eval import SenseIdCase

from .morphology_prior_exposure import _swewic_words, _unique
from .swewic_evaluation.inspect_publisher_zip import MEMBERS
from .sense_freeze import _surface

SWEFN_SCOPE = "Private sense-ID provenance/alignment and evaluation only; aggregate reporting, no training or publisher rows"
SWEWIC_SCOPE = "#162 private exposure audit only; no training, scoring or publication"
PINS = {
    "swefn-2-0.json.zip": (1030662, "ff037c3061904e746eb650878131b1dc64c4851b390843e2fa1d794b1328ce12",
        "swefn-2-0.json", (3197115, "b21d5ecea5f784016a573ea637ee6326c45167b84f768cc9b60b8e7616661f57"),
        (176, "86310b9d6135957f28f9a3c9ac1b08d3b680cc932a3ba86a6567b22c98ab79bf")),
    "swefn-2-0.tsv.zip": (992876, "f34d1954ada5d9ba6b495b9e1ecfb56f6ec661bbdb17b82310a0fabac5175b35",
        "swefn-2-0.tsv", (2772194, "932a7825e954490a76c09ec50147eb753790086581d4e814d244f686c51ade45"),
        (284, "44749ce7fa93051f582fb5a82d7c6409068210cfdb86089d45a5a9a6ae4c8371")),
}
SW_PIN = (601758, "5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1")
_LU = re.compile(r"(.+)\.\.([0-9]+)\Z")
_MARK = re.compile(r"\[([^\[\]\s]+)\s+([^\[\]]+)\]")


def _sha(raw):
    return sha256(raw).hexdigest()


def _pin(raw, pin):
    if type(raw) is not bytes or (len(raw), _sha(raw)) != pin:
        raise ValueError("unexpected original or member identity")


def verify_receipt(raw, receipt_raw, receipt_digest, *, source, filename, scope):
    """Check exact native caller-pin receipt and separately supplied scope."""
    if (type(receipt_raw) is not bytes or not 0 < len(receipt_raw) <= 128 * 1024
            or _sha(receipt_raw) != receipt_digest):
        raise ValueError("pinned receipt required")
    try:
        r = json.loads(receipt_raw, object_pairs_hook=_unique)
    except (UnicodeError, ValueError):
        raise ValueError("invalid native receipt") from None
    if (type(r) is not dict or type(r.get("schema_version")) is not int
            or r["schema_version"] != 1
            or r.get("record_type") != "CALLER_PINNED_BYTES_ONLY"
            or r.get("source_id") != source or r.get("original_filename") != filename
            or r.get("operator_use_scope") != scope
            or type(r.get("bytes_verified")) is not int or r["bytes_verified"] != len(raw)
            or r.get("sha256") != _sha(raw)
            or not isinstance(r.get("permission_evidence_ref"), str)
            or not r["permission_evidence_ref"].strip()
            or any(r.get(k) is not False for k in (
                "bytes_in_git", "training_authorized", "rights_independently_authenticated",
                "catalog_independently_attested", "point_in_time_verified"))):
        raise ValueError("receipt or authorized use differs")


def _member(raw, filename):
    length, digest, member, payload_pin, side_pin = PINS[filename]
    _pin(raw, (length, digest))
    side = "__MACOSX/._" + member
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        infos = archive.infolist()
        if (len(infos) != 2 or {x.filename for x in infos} != {member, side}
                or any(x.flag_bits & 1 for x in infos)):
            raise ValueError("unexpected archive layout")
        for name, pin in ((member, payload_pin), (side, side_pin)):
            if archive.getinfo(name).file_size != pin[0]:
                raise ValueError("unexpected member size")
            _pin(archive.read(name), pin)
        return archive.read(member)


def _strings(value):
    if isinstance(value, str):
        return (value,)
    if isinstance(value, list) and all(type(v) is str for v in value):
        return tuple(value)
    raise ValueError("unexpected field type")


def json_frames(raw):
    try:
        rows = json.loads(raw, object_pairs_hook=_unique)
        if type(rows) is not list:
            raise ValueError("unexpected frame collection")
        return tuple((r["frame"], _strings(r.get("LU", [])),
                      _strings(r.get("examples", []))) for r in rows)
    except (KeyError, TypeError, UnicodeError, ValueError):
        raise ValueError("invalid JSON frame representation") from None


def tsv_frames(raw):
    """Read only the frame name, LU list and full example field."""
    result = []
    active = None
    for line in raw.decode("utf-8").splitlines():
        if line.startswith("@"):
            active = [line[1:], [], []]
            result.append(active)
            section = None
        elif active is None:
            if line.strip():
                raise ValueError("record before frame header")
        elif line.startswith("\t"):
            if section == "examples":
                active[2].append(line[1:])
        else:
            fields = line.split("\t")
            section = fields[0]
            if section == "LU":
                if active[1]:
                    raise ValueError("repeated lexical unit field")
                active[1].extend(fields[1:])
            elif section == "examples":
                if len(fields) != 1 or active[2]:
                    raise ValueError("unexpected example field")
    return tuple((name, tuple(lus), tuple(examples)) for name, lus, examples in result)


def lemma(sense):
    match = _LU.fullmatch(sense)
    if match is None or not match[1].isalpha():
        return None
    return _surface(match[1])


def _marked(example):
    marks = list(_MARK.finditer(example))
    if not marks or any(c in _MARK.sub("", example) for c in "[]"):
        return "nonconforming_markup", None
    targets = [m for m in marks if m[1].casefold().startswith("lu")]
    if len(targets) != 1 or targets[0][1] != "LU":
        return "not_one_target", None
    target = targets[0]
    surface = target[2]
    if not surface.isalpha():
        return "nonalpha_target", None
    pieces, pos, size, offset = [], 0, 0, None
    for m in marks:
        chunk = example[pos:m.start()]
        pieces.extend((chunk, m[2]))
        size += len(chunk)
        if m is target:
            offset = size
        size += len(m[2])
        pos = m.end()
    pieces.append(example[pos:])
    text = "".join(pieces)
    occurrences = find_occurrences(text, surface)
    if (len(occurrences) != 1 or occurrences[0].start != offset
            or occurrences[0].end != offset + len(surface)):
        return "repeated_or_misaligned_target", None
    return None, (text, surface)


def record_key(text):
    # A conservative exact normalized text fingerprint, not original lineage.
    return _sha(" ".join(unicodedata.normalize("NFC", text).casefold().split()).encode())


@dataclass(frozen=True)
class Exposure:
    words: frozenset = field(repr=False)
    sense_ids: frozenset = field(repr=False)
    records: frozenset = field(repr=False)


def replay_swewic(raw, receipt, receipt_digest):
    _pin(raw, SW_PIN)
    verify_receipt(raw, receipt, receipt_digest, source="TOK-D031",
                   filename="swewic.zip", scope=SWEWIC_SCOPE)
    # Reuse the historical exact archive/member/schema verification; no score.
    words, splits = _swewic_words(raw)
    from .swewic_evaluation.source_preflight import read_jsonl, PUBLISHER_COUNTS
    from .swewic_evaluation.inspect_publisher_zip import MEMBER_SHA256
    senses, records = set(), set()
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        for split, name in MEMBERS.items():
            member = archive.read(name)
            parsed = read_jsonl(member, split=split, expected_sha256=MEMBER_SHA256[split],
                                expected_count=PUBLISHER_COUNTS[split][0])
            for item in parsed.cases:
                for focus in (item.first, item.second):
                    records.add(record_key(focus.document.text))
            for line in member.splitlines():
                meta = json.loads(line)["meta"]
                for key in ("first_sense_id", "second_sense_id"):
                    if not meta[key].strip():
                        raise ValueError("missing prior sense identity")
                    senses.add(meta[key])
    return Exposure(frozenset(words), frozenset(senses), frozenset(records)), {
        "splits": splits, "lexical_words": len(words), "sense_ids": len(senses),
        "normalized_context_records": len(records)}


def align_frames(jframes, tframes, exposure, *, authored_words):
    """Strict cross-format alignment and conservative, outcome-blind exclusions."""
    if len(jframes) != len(tframes):
        raise ValueError("cross-format frame number differs")
    for (jn, jl, _), (tn, tl, _) in zip(jframes, tframes, strict=True):
        if jn != tn or Counter(jl) != Counter(tl):
            raise ValueError("cross-format frame identity or lexical units differ")
    names = Counter(r[0] for r in jframes)
    inventory = defaultdict(set)
    for _, lus, _ in jframes:
        for lu in lus:
            key = lemma(lu)
            if key is not None:
                inventory[key].add(lu)
    reasons = Counter()
    candidates = []
    record_counts = Counter()
    matched_examples = 0
    for (name, lus, js), (_, _, ts) in zip(jframes, tframes, strict=True):
        jcounts, tcounts = Counter(js), Counter(ts)
        common = jcounts & tcounts
        matched_examples += sum(common.values())
        for example, count in common.items():
            why, marked = _marked(example)
            if marked is not None:
                record_counts[record_key(marked[0])] += max(jcounts[example], tcounts[example])
            if count != 1 or jcounts[example] != 1 or tcounts[example] != 1:
                reasons["repeated_source_record"] += count
                continue
            if names[name] != 1:
                reasons["duplicate_frame_identity"] += count
                continue
            if why:
                reasons[why] += count
                continue
            text, surface = marked
            key = _surface(surface)
            frame_ids = {lu for lu in lus if lemma(lu) == key}
            if len(frame_ids) != 1:
                reasons["no_unique_frame_lu"] += 1
                continue
            if len(inventory[key]) < 2:
                reasons["not_ambiguous_inventory"] += 1
                continue
            candidates.append(SenseIdCase(text, surface, (next(iter(frame_ids)),)))
    # Discard ALL repeated normalized records, irrespective of label agreement.
    unique = []
    for case in candidates:
        if record_counts[record_key(case.text)] != 1:
            reasons["duplicate_aligned_record"] += 1
        else:
            unique.append(case)
    before = defaultdict(set)
    for case in unique:
        before[_surface(case.surface)].add(case.gold[0])
    after = []
    for case in unique:
        key = _surface(case.surface)
        if record_key(case.text) in exposure.records:
            reasons["historical_exact_record"] += 1
        elif key in exposure.words or key in authored_words:
            reasons["historical_lexical_surface"] += 1
        elif inventory[key] & exposure.sense_ids:
            reasons["historical_inventory_sense"] += 1
        else:
            after.append(case)
    labels = defaultdict(set)
    for case in after:
        labels[_surface(case.surface)].add(case.gold[0])
    qualified = [c for c in after if len(labels[_surface(c.surface)]) >= 2]
    reasons["no_observed_contrast_after_exclusion"] = len(after) - len(qualified)
    return {
        "frames": len(jframes), "distinct_frames": len(names),
        "lexical_units": sum(len(lus) for _, lus, _ in jframes),
        "json_examples": sum(len(ex) for _, _, ex in jframes),
        "tsv_examples": sum(len(ex) for _, _, ex in tframes),
        "matched_examples": matched_examples,
        "aligned_ambiguous": len(candidates),
        "unique_aligned_ambiguous": len(unique),
        "pre_exclusion_surfaces": len(before),
        "pre_exclusion_contrast_surfaces": sum(len(v) >= 2 for v in before.values()),
        "pre_exclusion_contrast_occurrences": sum(len(before[_surface(c.surface)]) >= 2 for c in unique),
        "post_exposure_occurrences": len(after),
        "post_exposure_surfaces": len(labels),
        "post_exposure_contrast_occurrences": len(qualified),
        "post_exposure_contrast_surfaces": sum(len(v) >= 2 for v in labels.values()),
        "post_exposure_contrast_senses": len({g for c in qualified for g in c.gold}),
        "dispositions": dict(sorted(reasons.items())),
        "original_document_identity_available": False,
        "complete_historical_exposure": False,
        "admitted": False, "scored": False, "training_performed": False,
        "source_rows_published": False,
    }


def preflight(originals, exposure, *, authored_words):
    """Return only aggregates after verifying both originals and native receipts."""
    if set(originals) != set(PINS):
        raise ValueError("both pinned publisher views required")
    payloads = {}
    for filename, (raw, receipt, digest) in originals.items():
        verify_receipt(raw, receipt, digest, source="TOK-D028",
                       filename=filename, scope=SWEFN_SCOPE)
        payloads[filename] = _member(raw, filename)
    return align_frames(json_frames(payloads["swefn-2-0.json.zip"]),
                        tsv_frames(payloads["swefn-2-0.tsv.zip"]),
                        exposure, authored_words=authored_words)
