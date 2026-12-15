"""Audit against committed digest manifest and recompute the full row receipt.

Local integrity check, not an external signature or independent fresh gold.
"""
from hashlib import sha256
import json
from pathlib import Path

from benchmark import measure

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def audit(root: Path = ROOT, *, manifest: dict | None = None,
          receipt: bytes | None = None) -> None:
    here = root / "experiments" / "spelling_variant_evidence"
    if manifest is None:
        manifest = json.loads((here / "VERIFICATION_051.json").read_text(encoding="utf-8"))
    if receipt is None:
        receipt = (here / "receipt_051.json").read_bytes()
    if sha256(receipt).hexdigest() != manifest["receipt_sha256"]:
        raise ValueError("receipt digest mismatch")
    sources = manifest["source_sha256"]
    required = {
        "src/tokenizer_engine/spelling_variants.py",
        "tests/test_spelling_variants.py",
        "experiments/spelling_variant_evidence/fixture.py",
        "experiments/spelling_variant_evidence/benchmark.py",
        "experiments/spelling_variant_evidence/PROTOCOL_051.md",
    }
    if not required <= sources.keys():
        raise ValueError("incomplete source manifest")
    for path, digest in sources.items():
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("unsafe source manifest path")
        if sha256((root / relative).read_bytes()).hexdigest() != digest:
            raise ValueError(f"source digest mismatch: {path}")
    replay = (json.dumps(measure(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if replay != receipt:
        raise ValueError("full row replay differs")


if __name__ == "__main__":
    audit()
    print("EXP051 receipt and source digests verified; full row replay equal")
