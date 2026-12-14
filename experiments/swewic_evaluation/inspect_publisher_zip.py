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
MEMBER_SHA256 = {
    "train": "d1fc3bcf3444d57132a11d12c065d23eb890c4cae1f3bdc241f533dbc3063ea7",
    "dev": "42c7bf8deee24c2aa806fc40d5054a8d47d6fc9b5a73a8331d8f1ac7e356b9e7",
    "test": "48bad7e8309b62b78597514e31fa18c58b43834d0a709585fcf5d726299fd6e1",
}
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
            if digest != MEMBER_SHA256[split]:
                raise ValueError("publisher JSONL member checksum changed: " + split)
            checksums[split] = digest
            splits[split] = read_jsonl(raw, split=split, expected_sha256=digest,
                                       expected_count=PUBLISHER_COUNTS[split][0])
    # Original publisher dev/test contains exact duplicates; the default
    # audit_splits() still fails closed, while explicit source diagnostics
    # report every source row without dropping or silently relabeling cases.
    observed = audit_splits(splits, allow_known_overlap=True)
    clean = set(observed.clean_test_case_ids)
    router_clean = set(observed.router_eligible_clean_test_case_ids)
    clean_positive = sum(case.gold_same for case in splits["test"].cases
                         if case.case_id in clean)
    router_clean_positive = sum(case.gold_same for case in splits["test"].cases
                                if case.case_id in router_clean)
    def focus_category(focus):
        word = focus.mention.surface
        if any(c.isspace() for c in word):
            return "contains_whitespace"
        if any(not (c.isalnum() or c == "_") for c in word):
            return "includes_punctuation_or_symbol"
        return "word_rule_mismatch"
    nonrouter_categories = {
        split: {
            category: sum(
                not focus.router_compatible and focus_category(focus) == category
                for item in splits[split].cases for focus in (item.first, item.second)
            )
            for category in ("contains_whitespace",
                             "includes_punctuation_or_symbol",
                             "word_rule_mismatch")
        } for split in MEMBERS
    }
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
        "exact_pair_overlap": dict(observed.exact_pair_overlap),
        "swapped_pair_overlap": dict(observed.swapped_pair_overlap),
        "within_split_repeats": dict(observed.within_split_repeats),
        "conflicting_shared_labels": observed.conflicting_shared_labels,
        "overlap_source_row_ids": {
            name: list(rows) for name, rows in observed.overlap_case_ids.items()
        },
        "clean_test_case_count": len(observed.clean_test_case_ids),
        "router_eligible_clean_test_count":
            len(observed.router_eligible_clean_test_case_ids),
        "clean_test_label_counts": {
            "same_sense": clean_positive,
            "different_sense": len(clean) - clean_positive,
        },
        "router_eligible_clean_test_label_counts": {
            "same_sense": router_clean_positive,
            "different_sense": len(router_clean) - router_clean_positive,
        },
        "nonrouter_categories": nonrouter_categories,
        "router_eligible_clean_test_sha256": hashlib.sha256(json.dumps(
            observed.router_eligible_clean_test_case_ids,
            separators=(",", ":")
        ).encode("utf-8")).hexdigest(),
        "clean_test_case_ids_sha256": hashlib.sha256(json.dumps(
            observed.clean_test_case_ids, separators=(",", ":")
        ).encode("utf-8")).hexdigest(),
        "unrestricted_test_qualified": observed.unrestricted_test_qualified,
        "source_qualification": "level_1_original_bytes_and_schema_audited_with_leakage_diagnostics",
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
