"""Pinned, ephemeral inspection of public SweWiC 2.0 publisher originals.

The archive is downloaded only with the explicit --download option, or
supplied as a local path. No dataset rows, ZIP, or model weights are committed
to the public tokenizer-engine repository. Emitted receipt contains checksums,
counts and leakage diagnostics only, not sentence text or publisher metadata.
"""

from io import BytesIO
import argparse
import hashlib
import json
from pathlib import PurePosixPath
from pathlib import Path
import urllib.request
import zipfile

from experiments.swewic_evaluation.source_preflight import (
    PUBLISHER_COUNTS, audit_splits, read_jsonl,
)


URL = "https://svn.spraakbanken.gu.se/sb-arkiv/pub/swewic/2.0/swewic.zip"
ZIP_SHA256 = "5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1"
MEMBERS = {
    "train": "swewic/swewic_train.jsonl",
    "dev": "swewic/swewic_dev.jsonl",
    "test": "swewic/swewic_test.jsonl",
}
DOCUMENT = "swewic/swewic_documentation_sheet.tsv"
EXPECTED_BYTES = {
    "train": 2_229_310, "dev": 311_230, "test": 637_707,
}
EXPECTED_DOC_BYTES = 8_954
MAX_ZIP_BYTES = 2_000_000


def verify_zip(original: bytes) -> dict:
    if type(original) is not bytes or len(original) > MAX_ZIP_BYTES:
        raise ValueError("archive exceeds 2 MB hard limit")
    if hashlib.sha256(original).hexdigest() != ZIP_SHA256:
        raise ValueError("original SweWiC ZIP SHA256 does not match observed publisher")
    with zipfile.ZipFile(BytesIO(original), mode="r") as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        expected = set(MEMBERS.values()) | {DOCUMENT, "swewic/"}
        if len(names) != len(expected) or set(names) != expected:
            raise ValueError("publisher ZIP member set changed")
        if len(names) != len(set(names)):
            raise ValueError("duplicate ZIP member paths")
        for entry in infos:
            path = PurePosixPath(entry.filename)
            if (path.is_absolute() or ".." in path.parts or
                    "\\" in entry.filename or entry.flag_bits & 0x1):
                raise ValueError("invalid, unsafe or encrypted archive member")
        if (archive.getinfo(DOCUMENT).file_size != EXPECTED_DOC_BYTES or
                any(archive.getinfo(path).file_size != EXPECTED_BYTES[split]
                    for split, path in MEMBERS.items())):
            raise ValueError("publisher ZIP decompressed byte identities changed")
        document = archive.read(DOCUMENT)
        checksums = {}
        splits = {}
        for split, name in MEMBERS.items():
            raw = archive.read(name)
            digest = hashlib.sha256(raw).hexdigest()
            checksums[split] = digest
            splits[split] = read_jsonl(raw, split=split, expected_sha256=digest,
                                       expected_count=PUBLISHER_COUNTS[split][0])
    observed = audit_splits(splits)
    return {
        "source": "SweWiC 2.0 / Bouma 2023 / DOI 10.23695/cxtk-xe95",
        "source_url": URL,
        "zip_sha256": ZIP_SHA256,
        "archive_bytes": len(original),
        "documentation_sha256": hashlib.sha256(document).hexdigest(),
        "members": MEMBERS,
        "member_sha256": checksums,
        "member_bytes": EXPECTED_BYTES,
        "rows": dict(observed.rows),
        "positives": dict(observed.positives),
        "nonrouter_occurrences": dict(observed.nonrouter_occurrences),
        "exact_focus_overlap": dict(observed.exact_focus_overlap),
        "source_qualification": "level_1_original_bytes_and_schema_audited",
        "semantic_model_evaluated": False,
    }


def acquire_public_zip() -> bytes:
    with urllib.request.urlopen(URL, timeout=12) as response:
        original = response.read(MAX_ZIP_BYTES+1)
    if len(original) > MAX_ZIP_BYTES:
        raise ValueError("remote source exceeds size limit")
    return original


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Review public original ZIP without republishing examples")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--download", action="store_true", help="explicit network permission")
    group.add_argument("--file", type=Path, help="already acquired original ZIP")
    args = cli.parse_args()
    original = acquire_public_zip() if args.download else args.file.read_bytes()
    print("SOURCE_AUDIT_JSON=" + json.dumps(verify_zip(original), sort_keys=True))
