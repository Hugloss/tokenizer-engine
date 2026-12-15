"""Recompute compact per-document receipt and check source digests locally."""
from hashlib import sha256
import json
from pathlib import Path

from benchmark import measure

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def audit(*, manifest=None, receipt=None):
    if manifest is None:
        manifest = json.loads((HERE / "VERIFICATION_054.json").read_text(encoding="utf-8"))
    if receipt is None:
        receipt = (HERE / "receipt_054.json").read_bytes()
    if sha256(receipt).hexdigest() != manifest["receipt_sha256"]:
        raise ValueError("receipt digest mismatch")
    sources = manifest["source_sha256"]
    required = {
        "src/tokenizer_engine/spelling_variants.py",
        "src/tokenizer_engine/swedish_initial_sound.py",
        "src/tokenizer_engine/swedish_ascii_variants.py",
        "src/tokenizer_engine/variant_retrieval.py",
        "tests/test_variant_retrieval.py",
        "experiments/contextual_variant_retrieval/fixture.py",
        "experiments/contextual_variant_retrieval/benchmark.py",
        "experiments/contextual_variant_retrieval/PROTOCOL_054.md",
    }
    if not required <= sources.keys():
        raise ValueError("incomplete source manifest")
    for path, digest in sources.items():
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("unsafe source manifest path")
        if sha256((ROOT / relative).read_bytes()).hexdigest() != digest:
            raise ValueError("source digest mismatch: " + path)
    expected = (json.dumps(measure(), ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if receipt != expected:
        raise ValueError("row replay differs")


if __name__ == "__main__":
    audit()
    print("EXP054 source and receipt replay verified")
