"""Independent offline audit of original publisher-source readiness receipt.

No original Swedish sentence is shipped. Re-fetch/check original bytes with
inspect_publisher_zip for an online source replay; this auditor ensures the
archived summary and every source code blob are consistent and tamper-evident.
"""

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = Path(__file__).with_name("receipt_WSD005.json")
EXPECTED_RECEIPT_BLOB = "2ac177c463dc7ec21a8765f87911ef0f8980af68"


def git_blob_sha(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def audit_data(rec, *, source_check=True):
    require(rec["kind"] == "WSD005_real_source_readiness_no_model_predictions",
            "unsupported receipt")
    require(rec["source_model_predictions"] is False, "fabricated model predictions")
    require(rec["focused_tests_passed"] == 47 and
            rec["fixture_tests_only"] == 20, "focused test counts")
    require(rec["python"].startswith("3.11."), "Python version")
    require(re.fullmatch(r"[a-f0-9]{40}", rec["observed_source_commit"]) is not None,
            "source Git commit")
    if source_check:
        for path, key in (
            ("experiments/swewic_evaluation/source_preflight.py", "source_preflight"),
            ("experiments/swewic_evaluation/inspect_publisher_zip.py", "publisher_inspector"),
            ("src/tokenizer_engine/context_pair.py", "pairwise_api"),
            ("experiments/swewic_evaluation/PROTOCOL_WSD005.md", "protocol"),
        ):
            require(git_blob_sha(ROOT / path) == rec["code_blob_sha256_ids"][key],
                    "source Git blob mismatch: " + path)
    d = rec["observed"]
    require(d["source"].startswith("SweWiC 2.0"), "source origin")
    require(d["source_qualification"] ==
            "level_1_original_bytes_and_schema_audited_with_leakage_diagnostics",
            "source qualification")
    require(d["semantic_model_evaluated"] is False, "not a semantic experiment")
    require(d["zip_sha256"] ==
            "5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1",
            "original ZIP SHA")
    require(d["archive_bytes"] == 601758, "original ZIP length")
    require(d["member_sha256"] == {
        "train": "d1fc3bcf3444d57132a11d12c065d23eb890c4cae1f3bdc241f533dbc3063ea7",
        "dev": "42c7bf8deee24c2aa806fc40d5054a8d47d6fc9b5a73a8331d8f1ac7e356b9e7",
        "test": "48bad7e8309b62b78597514e31fa18c58b43834d0a709585fcf5d726299fd6e1",
    }, "source member identities")
    require(d["rows"] == {"train": 4486, "dev": 500, "test": 1000}, "split sizes")
    require(d["positives"] == {"train": 2243, "dev": 250, "test": 500},
            "source labels")
    require(d["nonrouter_occurrences"] == {"train": 45, "dev": 0, "test": 2},
            "router readiness")
    require(d["exact_pair_overlap"] == {
        "train__dev": 0, "train__test": 0, "dev__test": 1,
    }, "exact source overlap")
    require(d["overlap_source_row_ids"]["dev__test"] == [["dev:4", "test:455"]],
            "source duplicate provenance")
    require(d["swapped_pair_overlap"] == {
        "train__dev": 0, "train__test": 0, "dev__test": 0,
    }, "orientation-variant overlap")
    require(d["within_split_repeats"] == {
        "train": 0, "dev": 0, "test": 0,
    }, "within split repeats")
    require(d["conflicting_shared_labels"] == 0, "shared gold conflict")
    require(d["unrestricted_test_qualified"] is False, "leakage cannot be hidden")
    require(d["clean_test_case_count"] == 999, "clean test denominator")
    require(d["router_eligible_clean_test_count"] == 997, "router clean denominator")
    require(d["clean_test_label_counts"] == {
        "same_sense": 500, "different_sense": 499,
    }, "clean test balance")
    require(d["router_eligible_clean_test_label_counts"] == {
        "same_sense": 500, "different_sense": 497,
    }, "router-clean test balance")
    require(d["clean_test_case_ids_sha256"] ==
            "647cd74723ca989e8421ef12fa768c1f8f6ce3aa843347be2826e01c3bf4ed57",
            "clean test manifest identity")
    require(d["router_eligible_clean_test_sha256"] ==
            "201ab6f642a54a925fb40b96827214b99e89aaa1cca812485a7ce671868e3e9f",
            "clean router test manifest identity")
    require(d["exact_focus_overlap"] == {
        "train__dev": 228, "train__test": 366, "dev__test": 340,
    }, "focus overlap")
    return True


def audit_receipt(path=RECEIPT):
    require(git_blob_sha(path) == EXPECTED_RECEIPT_BLOB,
            "frozen receipt byte identity")
    return audit_data(json.loads(Path(path).read_text(encoding="utf-8")))


if __name__ == "__main__":
    assert audit_receipt()
    print("WSD005_RECEIPT_OK=5986 original rows; leakage and blocked model claims preserved")
