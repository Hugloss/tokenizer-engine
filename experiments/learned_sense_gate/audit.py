"""WSD002: independent receipt integrity, labels, cohort and metric checks."""

import argparse
import base64
import hashlib
import json
import lzma
from pathlib import Path

from benchmark import canonical, run
from pack import create, unpack_choices, ARM_SPLITS
from fixture import SENSES, SEED, SIZE, cases


COMPRESSED_SHA256 = "e565a50cb16c9d58448bd18e1cb2cd2d39a1991c7c6e759a6abace39f43562a8"
ORIGINAL_SHA256 = "9436abc18b94ec2aca1b78389afa8cd90bc4774aec85311dff5d5a10def5f73a"


def verify(receipt: bytes, *, base64_encoded: bool = False) -> dict:
    if base64_encoded:
        if len(receipt) > 16000:
            raise ValueError("base64 receipt exceeds bounded limit")
        try:
            receipt = base64.b64decode(receipt.strip(), validate=True)
        except Exception as exc:
            raise ValueError("invalid base64 receipt") from exc
    if len(receipt) > 10000:
        raise ValueError("compressed receipt exceeds bounded limit")
    if hashlib.sha256(receipt).hexdigest() != COMPRESSED_SHA256:
        raise ValueError("compressed receipt SHA-256 mismatch")
    decomp = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    try:
        original = decomp.decompress(receipt, max_length=400000)
    except lzma.LZMAError as exc:
        raise ValueError("corrupt XZ compressed receipt") from exc
    if not decomp.eof or decomp.unused_data or len(original) >= 400000:
        raise ValueError("incomplete, trailing or oversized XZ stream")
    if hashlib.sha256(original).hexdigest() != ORIGINAL_SHA256:
        raise ValueError("original receipt SHA-256 mismatch")
    try:
        payload = json.loads(original)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("invalid JSON") from exc
    if canonical(payload) != original:
        raise ValueError("noncanonical JSON receipt")
    if payload.get("study") != "WSD002" or payload.get("cohort_sizes") != SIZE:
        raise ValueError("unexpected study metadata")
    if payload.get("seeds") != SEED or payload.get("protocol_git_blob_sha1") != "f9a0543d9a1dfa0ef8ebe1a50d707e6836a751fc":
        raise ValueError("unexpected frozen protocol or seeds")
    if len(payload.get("rows", [])) != 900:
        raise ValueError("incomplete per-row evidence")
    # Independently recheck exact cohort/arm cardinality, per-row labels and
    # all count metrics without calling the benchmark's summarizer.
    for arm in ("equal_family", "learned_family"):
        for split in ("validation", "test", "shift"):
            original_cases = {c.case_id: c for c in cases(split)}
            selected_rows = [r for r in payload["rows"] if r["arm"] == arm and r["split"] == split]
            if len(selected_rows) != SIZE[split] or {r["case_id"] for r in selected_rows} != set(original_cases):
                raise ValueError("incomplete or duplicated cohort IDs")
            for row in selected_rows:
                if (row["gold"] != original_cases[row["case_id"]].gold or
                        row["choice"] not in (*SENSES, None) or
                        len(row["scores"]) != 2 or
                        abs(sum(x[1] for x in row["scores"]) - 1) > 1e-10):
                    raise ValueError("invalid labels, sense decision or probability totals")
            report = payload["metrics"][arm][split]
            covered = [r for r in selected_rows if r["choice"] is not None]
            unsafe = sum(r["choice"] != r["gold"] for r in covered)
            if (report["n"] != SIZE[split] or report["selected"] != len(covered) or
                    report["abstained"] != SIZE[split] - len(covered) or
                    report["unsafe"] != unsafe or
                    report["correct_selected"] != len(covered) - unsafe or
                    report["correct_decisions"] != sum(r["choice"] == r["gold"] for r in selected_rows) or
                    report["ambiguous"] != sum(c.gold is None for c in original_cases.values()) or
                    report["ambiguous_selected"] != sum(r["gold"] is None for r in covered)):
                raise ValueError("inconsistent cohort aggregate")
    fresh = canonical(run())
    if original != fresh:
        raise ValueError("frozen source/inputs do not reproduce the archived rows")
    return {"audited": True, "rows": len(payload["rows"]),
            "source_sha256": payload["source_sha256"],
            "learned_test_unsafe": payload["metrics"]["learned_family"]["test"]["unsafe"],
            "learned_shift_unsafe": payload["metrics"]["learned_family"]["shift"]["unsafe"]}


def verify_packed(source: bytes) -> dict:
    """Audit packed per-row projection by regenerating the exact original.

    This is a replay-dependent compact archive, not a standalone copy of the
    241,565-byte original JSON. The original SHA is independently frozen.
    """
    if len(source) > 8000 or hashlib.sha256(source).hexdigest() != (
            "07afd60f3d7f0e470d0139e4943e74f2348d30bb5e610b9be28d4ab202dc8af0"):
        raise ValueError("packed receipt SHA-256 mismatch")
    try:
        packed = json.loads(source)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("invalid packed receipt") from exc
    if canonical(packed) != source or packed.get("study") != "WSD002-packed-replay-v1":
        raise ValueError("packed receipt noncanonical")
    fresh = run()
    if packed.get("original_json_sha256") != hashlib.sha256(canonical(fresh)).hexdigest():
        raise ValueError("original JSON digest mismatch")
    for arm, split in ARM_SPLITS:
        rows = [r for r in fresh["rows"] if r["arm"] == arm and r["split"] == split]
        unit = packed["rows"][f"{arm}:{split}"]
        if unpack_choices(unit["choices_2bit_base64"], len(rows)) != tuple(r["choice"] for r in rows):
            raise ValueError("packed per-row predictions differ")
        check = hashlib.sha256(canonical([[r["case_id"], r["scores"]] for r in rows])).hexdigest()
        if unit["score_sha256"] != check:
            raise ValueError("packed per-row score digest differs")
    if canonical(create()) != source:
        raise ValueError("packed receipt differs from regenerated projection")
    compressed = lzma.compress(canonical(fresh), preset=6, format=lzma.FORMAT_XZ)
    return verify(compressed)


def audit(path):
    contents = Path(path).read_bytes()
    if str(path).endswith(".packed.json"):
        return verify_packed(contents)
    return verify(contents, base64_encoded=str(path).endswith(".b64"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt")
    args = parser.parse_args()
    print(json.dumps(audit(args.receipt), sort_keys=True))
