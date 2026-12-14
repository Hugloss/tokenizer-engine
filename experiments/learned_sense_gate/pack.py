"""Lossless-in-replay packing of WSD002 deterministic per-row evidence.

This compact projection does not store raw probability floats. Those are
reconstructed from frozen executable source and checked against the exact
SHA-256 of the full 241,565-byte original JSON receipt.
"""

import argparse
import base64
import hashlib
import json
from pathlib import Path

from benchmark import run, canonical

VALUES = {"travel": 0, "demolition": 1, None: 2}
REVERSE = ("travel", "demolition", None)
ARM_SPLITS = tuple((arm, split) for arm in ("equal_family", "learned_family")
                   for split in ("validation", "test", "shift"))


def pack_choices(choices):
    bits = bytearray()
    for i in range(0, len(choices), 4):
        chunk = choices[i:i+4]
        value = sum(VALUES[c] << (2 * j) for j, c in enumerate(chunk))
        bits.append(value)
    return base64.b64encode(bytes(bits)).decode("ascii")


def unpack_choices(encoded, n):
    data = base64.b64decode(encoded, validate=True)
    if len(data) != (n+3)//4:
        raise ValueError("bad packed count")
    codes = [((value >> (2 * j)) & 3) for value in data for j in range(4)]
    if any(v > 2 for v in codes[:n]) or any(v != 0 for v in codes[n:]):
        raise ValueError("invalid packed choice or trailing padding")
    return tuple(REVERSE[code] for code in codes[:n])


def create():
    data = run()
    packed = {}
    for arm, split in ARM_SPLITS:
        rows = [r for r in data["rows"] if r["arm"] == arm and r["split"] == split]
        packed[f"{arm}:{split}"] = {
            "choices_2bit_base64": pack_choices([r["choice"] for r in rows]),
            "score_sha256": hashlib.sha256(canonical([[r["case_id"], r["scores"]]
                                                       for r in rows])).hexdigest(),
        }
    return {"study": "WSD002-packed-replay-v1",
            "original_json_sha256": hashlib.sha256(canonical(data)).hexdigest(),
            "source_sha256": data["source_sha256"],
            "training_sha256": data["model"]["training_sha256"],
            "model_weights": data["model"]["weights"],
            "policies": data["policies"],
            "metrics": data["metrics"],
            "n_original_rows": len(data["rows"]),
            "rows": packed}


def write(path):
    target = Path(path)
    if target.exists():
        raise FileExistsError("never overwrite a preexisting receipt")
    target.write_bytes(canonical(create()))
    print(target.name, len(target.read_bytes()), hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    args = p.parse_args()
    write(args.output)
