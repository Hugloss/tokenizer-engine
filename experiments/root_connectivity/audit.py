"""EXP010 independent admission and exact deterministic replay of frozen receipt."""

import argparse
import hashlib
import json
import lzma
from pathlib import Path

from benchmark import experiment

SOURCE_COMMIT = "d3b2c58fd99f10836048084ccea15b538f06bbf4"
RAW_SHA256 = "51e2994f915de52c423b351e8698110fa2ce53460fd22c4635600b62ce18884b"
PACKED_SHA256 = "72e002055f237a8682829b4da9d036644ec49423c30a38639537634636a6cd1f"
EXPECTED_SOURCE_HASHES = {
    "benchmark.py": "a8fcc02be7645313f78233e9215c66658d271913987e2b2a5f20325f6bb1e461",
    "connectivity.py": "a485229bb965d1352a12f48edca9b7ae4dc93183cf4a3f2f34fc0dbe74263b13",
    "preflight.py": "1813bad0703871693e2d0a08f659612c08a29c12f4f8beaa8a88b2b7687ef1ba",
}
MAX_COMPRESSED = 64_000
MAX_RAW = 1_000_000


def audit_bytes(packed: bytes, *, source_paths: dict[str, Path]) -> dict:
    if len(packed) > MAX_COMPRESSED or hashlib.sha256(packed).hexdigest() != PACKED_SHA256:
        raise ValueError("compressed receipt hash/size mismatch")
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    try:
        raw = decoder.decompress(packed, max_length=MAX_RAW+1)
    except (lzma.LZMAError, EOFError) as exc:
        raise ValueError("receipt is not valid bounded XZ") from None
    if not decoder.eof or decoder.unused_data or len(raw)>MAX_RAW:
        raise ValueError("invalid or oversized receipt stream")
    if hashlib.sha256(raw).hexdigest() != RAW_SHA256:
        raise ValueError("original raw JSON checksum mismatch")
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("receipt JSON invalid") from None
    if data["source_commit"] != SOURCE_COMMIT:
        raise ValueError("frozen source commit changed")
    if data["source_sha256"] != EXPECTED_SOURCE_HASHES:
        raise ValueError("source hash manifest changed")
    if set(source_paths) != set(EXPECTED_SOURCE_HASHES):
        raise ValueError("missing or additional source path")
    for key, path in source_paths.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != EXPECTED_SOURCE_HASHES[key]:
            raise ValueError("frozen source file differs from evaluated file")
    if data["cpu_affinity"] != [0,1] or data["result"]["model_fits"] != 0 or data["result"]["real_dataset_rows"] != 0:
        raise ValueError("scope or CPU verification was altered")
    # Validate scenario and count arithmetic independently of benchmark output.
    if set(data["result"]["graph_cases"]) != {"separated","chain","star","singletons"}:
        raise ValueError("missing preregistered graph scenario")
    for name, result in data["result"]["graph_cases"].items():
        total = result["source_rows"]
        if result["root_hash"]["assigned"] + result["root_hash"]["excluded"] != total:
            raise ValueError(f"hash split count mismatch: {name}")
        c = result["connected_component_assignment"]
        if c["assigned_source_rows"] != total:
            raise ValueError(f"component split lost rows: {name}")
        if sum(x["words"] for x in c["actual_cohorts"].values()) != total:
            raise ValueError(f"component cohort total mismatch: {name}")
    if set(data["result"]["uncertainty"]) != {"shared_root_cluster_effect","within_root_cluster_balanced_control"}:
        raise ValueError("missing uncertainty negative control")
    if data["result"] != experiment():
        raise ValueError("frozen original JSON results do not replay exactly")
    return {"verified": True, "source_commit": SOURCE_COMMIT,
            "source_sha256": EXPECTED_SOURCE_HASHES,
            "raw_sha256": RAW_SHA256, "compressed_sha256": PACKED_SHA256,
            "scenarios": 4, "bootstrap_conditions": 2,
            "note": "fictional-only; no Swedish data, training, or tokenizer performance gain"}


def audit_file(path: Path, *, preflight_path: Path):
    folder = Path(__file__).parent
    return audit_bytes(path.read_bytes(), source_paths={
        "benchmark.py": folder / "benchmark.py",
        "connectivity.py": folder / "connectivity.py",
        "preflight.py": preflight_path,
    })


def main():
    import preflight
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, default=Path(__file__).with_name("receipt_010.json.xz"))
    args = parser.parse_args()
    print(json.dumps(audit_file(args.receipt, preflight_path=Path(preflight.__file__)), sort_keys=True))


if __name__ == "__main__":
    main()
