"""WSD006 real SweWiC 2.0 pair baseline runner; publisher text stays ephemeral.

Exactly one read/parse pass per publisher member, then caller-owned immutable
ReadSplit records are explicitly shared across auditing, feature preparation
and multiple model baselines. Do NOT commit original ZIP or source sentences.
"""
from io import BytesIO
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import zipfile

from experiments.swewic_evaluation import inspect_publisher_zip as publisher
from experiments.swewic_evaluation.source_preflight import (
    PUBLISHER_COUNTS, audit_splits, read_jsonl,
)
from experiments.swewic_context_baselines.model import (
    prepare_pair_observations, fit_train_and_select_dev,
    three_baseline_predictions, evaluate_cohort,
)

DOCUMENT_SHA256 = "e13c5b115d7e3a143825e56cea6890df3fb70ac66c8d37c5d2714c71045a8c5c"
CLEAN_IDS_SHA256 = "647cd74723ca989e8421ef12fa768c1f8f6ce3aa843347be2826e01c3bf4ed57"
ROUTER_IDS_SHA256 = "201ab6f642a54a925fb40b96827214b99e89aaa1cca812485a7ce671868e3e9f"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_splits_once(original: bytes):
    """Reuse exact frozen WSD005 hash constants, no extra verification reparse."""
    if type(original) is not bytes or len(original) > publisher.MAX_ZIP_BYTES:
        raise ValueError("unapproved publisher ZIP type/size")
    if len(original) != 601758 or sha(original) != publisher.ZIP_SHA256:
        raise ValueError("publisher ZIP fingerprint changed; do not train")
    expected = set(publisher.MEMBERS.values()) | {publisher.DOCUMENT, "swewic/"}
    splits = {}
    with zipfile.ZipFile(BytesIO(original), "r") as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        if len(names) != len(expected) or set(names) != expected or len(names) != len(set(names)):
            raise ValueError("publisher member manifest mismatch")
        if any(entry.flag_bits & 0x1 or ".." in entry.filename.split("/")
               or entry.filename.startswith("/") or "\\" in entry.filename
               for entry in infos):
            raise ValueError("unsafe publisher ZIP member")
        if (archive.getinfo(publisher.DOCUMENT).file_size != publisher.EXPECTED_DOC_BYTES
                or any(archive.getinfo(name).file_size != publisher.EXPECTED_BYTES[split]
                       for split, name in publisher.MEMBERS.items())):
            raise ValueError("publisher decompressed sizes differ from WSD005")
        document = archive.read(publisher.DOCUMENT)
        if sha(document) != DOCUMENT_SHA256:
            raise ValueError("publisher legal/document sheet changed")
        for split, member in publisher.MEMBERS.items():
            raw = archive.read(member)  # EXACTLY ONE original member read
            digest = sha(raw)
            if digest != publisher.MEMBER_SHA256[split]:
                raise ValueError("publisher member SHA256 mismatch: " + split)
            splits[split] = read_jsonl(
                raw, split=split, expected_sha256=digest,
                expected_count=PUBLISHER_COUNTS[split][0],
            )  # EXACTLY ONE source parse per split
    report = audit_splits(splits, allow_known_overlap=True)
    if (dict(report.rows) != {"train":4486,"dev":500,"test":1000}
            or dict(report.exact_pair_overlap) != {
                "train__dev":0, "train__test":0, "dev__test":1,
            } or tuple(report.overlap_case_ids["dev__test"]) != (("dev:4","test:455"),)
            or len(report.clean_test_case_ids) != 999
            or len(report.router_eligible_clean_test_case_ids) != 997
            or report.unrestricted_test_qualified):
        raise ValueError("source leakage/denominators no longer match frozen WSD005")
    def ids_hash(ids):
        return sha(json.dumps(tuple(ids), separators=(",",":")).encode())
    if (ids_hash(report.clean_test_case_ids) != CLEAN_IDS_SHA256 or
            ids_hash(report.router_eligible_clean_test_case_ids) != ROUTER_IDS_SHA256):
        raise ValueError("clean test source identity changed")
    return splits, report


def run(original: bytes, *, source_commit: str) -> dict:
    if (type(source_commit) is not str or len(source_commit) != 40 or
            any(char not in "0123456789abcdef" for char in source_commit)):
        raise ValueError("frozen full Git SHA source identity required")
    if not hasattr(os, "sched_getaffinity") or len(os.sched_getaffinity(0)) != 2:
        raise RuntimeError("exactly two CPU affinity cores are required")
    cores = sorted(os.sched_getaffinity(0))
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("hash seed 0 required for frozen experiment")
    sources, audit = source_splits_once(original)
    # TRAIN and DEV are prepared and fitted BEFORE test feature extraction.
    train = prepare_pair_observations(sources["train"])
    dev = prepare_pair_observations(sources["dev"])
    frozen = fit_train_and_select_dev(train, dev)
    # Audit original fitted policy and validation-only prediction threshold.
    if frozen.train_sha256 != train.feature_sha256 or frozen.dev_sha256 != dev.feature_sha256:
        raise AssertionError("fitted model lacks exact train/dev source identity")
    test = prepare_pair_observations(sources["test"])
    by_cohort = {
        "development_500": (dev, tuple(dev.case_ids)),
        "original_test_1000_contaminated_diagnostic": (test, tuple(test.case_ids)),
        "exact_pair_clean_test_999": (test, audit.clean_test_case_ids),
        "router_eligible_clean_test_997": (
            test, audit.router_eligible_clean_test_case_ids),
    }
    precomputed = {
        "dev": three_baseline_predictions(frozen, dev),
        "test": three_baseline_predictions(frozen, test),
    }
    scores = {
        key: evaluate_cohort(obs, precomputed["dev" if obs.split=="dev" else "test"],
                             ids)
        for key,(obs,ids) in by_cohort.items()
    }
    # B0 is an exact fixed reference. Never show a regression as a success.
    if any(scores[k]["B0_always_same"]["correct"] !=
           (250 if k=="development_500" else 500)
           for k in scores):
        # The clean sample removes one different-sense case, so same=500.
        raise AssertionError("expected publisher 50%/source derived B0 labels")
    metadata = {
        "kind": "WSD006_real_swedish_binary_pair_predictions_level2_no_sense_ids",
        "source_commit": source_commit,
        "swewic_zip_sha256": publisher.ZIP_SHA256,
        "swewic_members_sha256": dict(publisher.MEMBER_SHA256),
        "source_rights": "SweWiC 2.0 Bouma 2023 / Sprakbanken / DOI 10.23695/cxtk-xe95 / CC BY-SA 4.0 full",
        "python": platform.python_version(),
        "cpu_affinity": cores,
        "hash_seed": os.environ["PYTHONHASHSEED"],
        "train_rows": len(train.labels), "dev_rows": len(dev.labels),
        "test_rows": len(test.labels),
        "nonrouter_occurrences": dict(audit.nonrouter_occurrences),
        "known_dev_test_overlap_case_ids": [list(x) for x in
                                            audit.overlap_case_ids["dev__test"]],
        "clean_case_ids_sha256": CLEAN_IDS_SHA256,
        "router_clean_case_ids_sha256": ROUTER_IDS_SHA256,
        "feature_order": [
            "whole_jaccard", "window_jaccard",
            "nearest_left_same", "nearest_right_same",
            "local_bigram_jaccard", "local_char_trigram_jaccard",
            "focus_form_same", "relative_window_length_difference",
            "relative_focus_position_difference",
        ],
        "train_features_sha256": train.feature_sha256,
        "development_features_sha256": dev.feature_sha256,
        "test_features_sha256": test.feature_sha256,
        "train_steps": 250,
        "fixed_learning_rate": 0.25,
        "fixed_l2": 0.03,
        "dev_threshold_search": [0.35,0.40,0.45,0.50,0.55,0.60,0.65],
        "selected_threshold_dev_only": frozen.dev_threshold,
        "dev_selected_correct": frozen.dev_selected_correct,
        "model_sha256_without_weights": frozen.model_sha256,
        "scores": scores,
        "source_model_prediction_type": "binary same/different only; no per-mention sense IDs",
        "natural_swedish_model": True,
        "generative_tokenizer_quality_claim": False,
        "model_weights_or_original_sentences_committed": False,
    }
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", action="store_true")
    source.add_argument("--zip", type=Path)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("refuse to overwrite an existing original receipt")
    raw = publisher.acquire_public_zip() if args.download else args.zip.read_bytes()
    receipt = run(raw, source_commit=args.source_commit)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(receipt, file, ensure_ascii=False, sort_keys=True,
                  separators=(",",":"), allow_nan=False)
        file.write("\n")
    # Only numerical summaries: no original sentences or fitted model weights.
    for name in ("development_500", "original_test_1000_contaminated_diagnostic",
                 "exact_pair_clean_test_999", "router_eligible_clean_test_997"):
        print(json.dumps({"cohort":name,
                          "scores":receipt["scores"][name],
                          "model_sha256":receipt["model_sha256_without_weights"],
                          "dev_selected_threshold":receipt["selected_threshold_dev_only"]},
                         ensure_ascii=False,sort_keys=True))


if __name__ == "__main__":
    main()
