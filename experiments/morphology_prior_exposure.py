"""Private exposure-only replay of already-used lexical sources.

No download, model prediction, new gold or vocabulary export. The caller
must have separately approved original receipt scope. Exact publisher bytes,
archive members and prior schema are verified before conservative exclusion.
"""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
import zipfile

from .morphology_exposure_audit import ExposureAudit, _words
from .morphology_partition import _digest
from .swewic_evaluation.inspect_publisher_zip import (
    DOCUMENT, EXPECTED_BYTES, EXPECTED_DOC_BYTES, MEMBERS, MEMBER_SHA256, ZIP_SHA256,
)
from .swewic_evaluation.source_preflight import PUBLISHER_COUNTS, read_jsonl

SCOPE = "C7/C8 private prior lexical exposure only; aggregates only"
_CODE = {
    "CodeRoomor_v01_lemgramView.csv": (16230, ("Lemgram", "Sense", "Analysis", "Segmentation", "Pattern", "RealRoot")),
    "CodeRoomor_v01_morphemeView.csv": (4986, ("Morpheme", "Examples")),
}
_DOC_SHA = "e13c5b115d7e3a143825e56cea6890df3fb70ac66c8d37c5d2714c71045a8c5c"


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt field")
        result[key] = value
    return result


def _original(raw, receipt_raw, receipt_sha, *, source_id, filename):
    # Reject mismatched scope even if the original matches the historical pin.
    if (type(raw) is not bytes or type(receipt_raw) is not bytes
            or not 0 < len(receipt_raw) <= 128 * 1024
            or sha256(receipt_raw).hexdigest() != receipt_sha):
        raise ValueError("pinned exposure receipt required")
    try:
        receipt = json.loads(receipt_raw, object_pairs_hook=_unique)
    except (UnicodeError, ValueError):
        raise ValueError("invalid exposure receipt") from None
    if (type(receipt) is not dict or type(receipt.get("schema_version")) is not int
            or receipt["schema_version"] != 1
            or receipt.get("record_type") != "CALLER_PINNED_BYTES_ONLY"
            or receipt.get("source_id") != source_id
            or receipt.get("original_filename") != filename
            or receipt.get("operator_use_scope") != SCOPE
            or not isinstance(receipt.get("permission_evidence_ref"), str)
            or not receipt["permission_evidence_ref"].strip()
            or type(receipt.get("bytes_verified")) is not int
            or receipt["bytes_verified"] != len(raw)
            or receipt.get("sha256") != sha256(raw).hexdigest()
            or any(receipt.get(k) is not False for k in (
                "bytes_in_git", "training_authorized", "rights_independently_authenticated",
                "catalog_independently_attested", "point_in_time_verified"))):
        raise ValueError("original differs from exposure-only receipt")
    return {"bytes": len(raw), "sha256": receipt["sha256"], "receipt_sha256": receipt_sha}


def _csv_words(raw, *, fields, expected_rows):
    words = set()
    try:
        reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not set(fields).issubset(headers):
            raise ValueError("unexpected historic CSV columns")
        count = 0
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("unexpected historic CSV row width")
            count += 1
            for field in fields:
                words.update(_words(row[field]))
    except (UnicodeError, csv.Error):
        raise ValueError("invalid historic CSV encoding or structure") from None
    if count != expected_rows or not words:
        raise ValueError("historic CSV row count or inventory differs")
    return words


def _swewic_words(raw):
    # Reuse frozen WSD005 archive identities and the existing schema parser;
    # all contexts previously processed are exposure, regardless of split/label.
    if len(raw) != 601758 or sha256(raw).hexdigest() != ZIP_SHA256:
        raise ValueError("historic SweWiC archive differs")
    words = set()
    per_split = {}
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        expected = set(MEMBERS.values()) | {DOCUMENT, "swewic/"}
        if len(names) != len(expected) or set(names) != expected or any(e.flag_bits & 1 for e in infos):
            raise ValueError("historic SweWiC archive members differ")
        document = archive.getinfo(DOCUMENT)
        if document.file_size != EXPECTED_DOC_BYTES or sha256(archive.read(DOCUMENT)).hexdigest() != _DOC_SHA:
            raise ValueError("historic SweWiC documentation differs")
        for split, name in MEMBERS.items():
            if archive.getinfo(name).file_size != EXPECTED_BYTES[split]:
                raise ValueError("historic SweWiC member size differs")
            member = archive.read(name)
            parsed = read_jsonl(member, split=split, expected_sha256=MEMBER_SHA256[split],
                                expected_count=PUBLISHER_COUNTS[split][0])
            scoped = set()
            for item in parsed.cases:
                for focus in (item.first, item.second):
                    scoped.update(_words(focus.document.text))
                    scoped.update(_words(focus.mention.surface))
            # Prior inspection may have seen lexical sense identifiers as well.
            # Do not project nonlexical source IDs or use any semantic labels.
            for line in member.splitlines():
                meta = json.loads(line).get("meta")
                if type(meta) is not dict or not {"first_sense_id", "second_sense_id"} <= meta.keys():
                    raise ValueError("historic SweWiC sense metadata differs")
                for key in ("first_sense_id", "second_sense_id"):
                    if type(meta[key]) is not str:
                        raise ValueError("historic SweWiC sense identifier differs")
                    scoped.update(_words(meta[key]))
            words.update(scoped)
            per_split[split] = {"rows": parsed.size, "lexical_tokens": len(scoped),
                                "sha256": MEMBER_SHA256[split]}
    return words, per_split


def replay_prior_exposure(*, previous_words, coderoomor, swewic):
    """Return in-memory union and aggregate counts; never serialize vocabulary.

    Each original is a (bytes, native receipt bytes, receipt SHA-256) triple.
    Historical source rows are not supplied to any analyzer or predictor.
    """
    if not isinstance(previous_words, (tuple, list)) or not previous_words or set(coderoomor) != set(_CODE):
        raise ValueError("previous inventory and both historic views required")
    vocabulary = set(previous_words)
    if any(type(word) is not str or not word.strip() or word != word.strip() for word in vocabulary):
        raise ValueError("invalid normalized prior inventory")
    proof = {}
    code_words = set()
    for filename, (count, fields) in _CODE.items():
        raw, receipt, digest = coderoomor[filename]
        info = _original(raw, receipt, digest, source_id="TOK-D001", filename=filename)
        projected = _csv_words(raw, fields=fields, expected_rows=count)
        code_words.update(projected)
        proof[filename] = dict(info, rows=count, lexical_tokens=len(projected), fields=fields)
    raw, receipt, digest = swewic
    sw_proof = _original(raw, receipt, digest, source_id="TOK-D031", filename="swewic.zip")
    sw_words, sw_splits = _swewic_words(raw)
    report = {
        "evidence_class": "historical-lexical-exposure-replay-v1",
        "prior_inventory_words": len(vocabulary),
        "coderoomor": proof, "coderoomor_union_words": len(code_words),
        "swewic": dict(sw_proof, splits=sw_splits, union_words=len(sw_words)),
        "new_coderoomor_words": len(code_words - vocabulary),
        "new_swewic_words": len(sw_words - (code_words | vocabulary)),
        "complete_historical_exposure": False, "training_performed": False,
        "new_source_gold_used": False, "source_rows_published": False,
    }
    vocabulary.update(code_words)
    vocabulary.update(sw_words)
    report.update(exposure_words=len(vocabulary), exposure_sha256=_digest(sorted(vocabulary)))
    return ExposureAudit(frozenset(vocabulary), json.dumps(report, sort_keys=True))
