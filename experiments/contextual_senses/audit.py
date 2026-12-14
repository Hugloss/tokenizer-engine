"""Independent EXP012 receipt consistency, source and per-mention arithmetic audit.

Does not import the benchmark scorer or its prediction methods. This checks
faithful reporting of the authored fixture, *not* real-world semantic validity.
"""

import argparse
import hashlib
import lzma
import json
from pathlib import Path
import re

from fixture import CASES


_ARMS = ("majority", "global_keyword", "hybrid_selective")
_GLOSS = {"travel": "körde bil", "demolition": "mejslade"}


def _metrics(rows):
    n = len(rows)
    selected = [r for r in rows if r["prediction"] is not None]
    correct = sum(r["prediction"] == (None if r["gold"] == "ambiguous"
                                         else r["gold"]) for r in rows)
    correct_selected = sum(r["prediction"] == r["gold"] for r in selected)
    return {"mentions": n, "correct_decisions": correct,
            "overall_decision_accuracy": round(correct / n, 6) if n else None,
            "resolved": len(selected), "abstained": n - len(selected),
            "coverage": round(len(selected) / n, 6) if n else None,
            "correct_resolved": correct_selected,
            "unsafe_expansions": sum(r["prediction"] is not None and
                                     r["prediction"] != r["gold"] for r in rows),
            "selective_accuracy": round(correct_selected / len(selected), 6)
            if selected else None,
            "unknown_abstained": sum(r["gold"] == "ambiguous" and
                                     r["prediction"] is None for r in rows)}


def audit(receipt: dict, *, source_root: Path | None = None):
    """Raise ValueError on corruption; return numeric verification summary."""
    root = source_root or Path(__file__).resolve().parents[2]
    if receipt.get("experiment") != "EXP012" or receipt.get("fixture_type") != "authored_synthetic":
        raise ValueError("unexpected experiment metadata")
    source_hashes = receipt.get("source_sha256")
    required_sources = {
        "src/tokenizer_engine/sense_fusion.py",
        "experiments/contextual_senses/PROTOCOL_012.md",
        "experiments/contextual_senses/fixture.py",
        "experiments/contextual_senses/AMENDMENT_012_01.md",
        "experiments/contextual_senses/benchmark.py",
    }
    if not isinstance(source_hashes, dict) or set(source_hashes) != required_sources:
        raise ValueError("source fingerprints missing or foreign")
    for path, digest in source_hashes.items():
        if not isinstance(path, str) or not path.startswith(("src/", "experiments/")):
            raise ValueError("unknown source path")
        file_path = root / path
        if not file_path.is_file() or hashlib.sha256(file_path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"source hash mismatch: {path}")
    rows = receipt.get("rows")
    if not isinstance(rows, list):
        raise ValueError("missing prediction rows")
    expected = {}
    for case in CASES:
        spans = list(re.finditer(r"(?<!\w)bilade(?!\w)", case.text, flags=re.IGNORECASE | re.UNICODE))
        if len(spans) != len(case.expected):
            raise ValueError("fixture count changed")
        for i, (span, gold) in enumerate(zip(spans, case.expected)):
            for arm in _ARMS:
                expected[(case.case_id, i, arm)] = (case, span, gold)
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("malformed row")
        key = (row.get("case_id"), row.get("occurrence"), row.get("arm"))
        if key in seen or key not in expected:
            raise ValueError("duplicate or foreign row")
        seen.add(key)
        case, span, gold = expected[key]
        if (row.get("split") != case.split or row.get("text") != case.text or
                row.get("gold") != gold or row.get("start") != span.start() or
                row.get("end") != span.end() or
                row.get("surface") != span.group()):
            raise ValueError("mismatched fixture span/label")
        prediction = row.get("prediction")
        if prediction not in (None, "travel", "demolition"):
            raise ValueError("invalid sense")
        expansion = _GLOSS.get(prediction, span.group())
        if (row.get("rendered_single") != case.text[:span.start()] + expansion +
                case.text[span.end():]):
            raise ValueError("invalid surface replacement")
        if key[2] == "majority":
            if prediction != "travel" or row.get("scores") != [] or row.get("evidence") != []:
                raise ValueError("majority baseline corrupted")
        elif key[2] == "global_keyword":
            lower = case.text.casefold()
            want = ("demolition" if any(w in lower for w in
                    ("golv", "betong", "vägg", "källare", "renover")) else
                    "travel" if any(w in lower for w in
                    ("till", "europa", "danmark", "norrland")) else None)
            if prediction != want or row.get("scores") != [] or row.get("evidence") != []:
                raise ValueError("global baseline corrupted")
        else:
            scores = row.get("scores")
            evidence = row.get("evidence")
            if (not isinstance(scores, list) or len(scores) != 2 or
                    not isinstance(evidence, list)):
                raise ValueError("missing hybrid score evidence")
            pool = {}
            for item in evidence:
                if (not isinstance(item, dict) or item.get("sense_id") not in _GLOSS or
                        type(item.get("strength")) not in (int, float) or
                        not 0 <= item["strength"] < float("inf") or
                        not isinstance(item.get("source"), str) or not item["source"]):
                    raise ValueError("invalid evidence")
                k = (item["sense_id"], item["source"])
                pool[k] = max(pool.get(k, 0), min(item["strength"], 3.0))
            calc = sorted(({"sense_id": sid,
                            "score": sum(val for (s, _), val in pool.items() if s == sid),
                            "sources": sorted({src for (s, src), v in pool.items()
                                               if s == sid and v > 0})}
                           for sid in _GLOSS), key=lambda r: (-r["score"], r["sense_id"]))
            normalised_scores = [{"sense_id": item.get("sense_id"),
                                  "score": item.get("score"),
                                  "sources": list(item.get("sources", ())) }
                                 for item in scores]
            if normalised_scores != calc:
                raise ValueError("hybrid score arithmetic mismatch")
            best, next_best = calc
            why = ("no_evidence" if not evidence or best["score"] == 0 else
                   "low_support" if best["score"] < 2 else
                   "too_few_sources" if len(best["sources"]) < 2 else
                   "conflicting_evidence" if best["score"] - next_best["score"] < 1 else
                   "selected")
            if (row.get("reason") != why or
                    prediction != (best["sense_id"] if why == "selected" else None)):
                raise ValueError("hybrid decision mismatch")
    if set(expected) != seen:
        raise ValueError("missing prediction rows")
    reported = receipt.get("summaries")
    if not isinstance(reported, dict) or set(reported) != {"dev", "validation", "test"}:
        raise ValueError("missing split summaries")
    for split in ("dev", "validation", "test"):
        if set(reported[split]) != set(_ARMS):
            raise ValueError("missing comparison arms")
        for arm in _ARMS:
            calc = _metrics([r for r in rows if r["split"] == split and r["arm"] == arm])
            if calc != reported[split][arm]:
                raise ValueError("metric totals changed")
    return {"passed": True, "cases": len(CASES), "mentions": len(expected) // len(_ARMS),
            "rows": len(rows), "source_hashes": len(source_hashes)}


def load_receipt(path: Path):
    """Read text JSON or bounded single-stream XZ JSON without trailing bytes."""
    data = path.read_bytes()
    if path.suffix == ".xz":
        if len(data) > 1024 * 1024:
            raise ValueError("compressed receipt too large")
        decoder = lzma.LZMADecompressor()
        try:
            decoded = decoder.decompress(data, max_length=512_001)
        except lzma.LZMAError as exc:
            raise ValueError("corrupt compressed receipt") from exc
        if len(decoded) > 512_000 or not decoder.eof or decoder.unused_data:
            raise ValueError("oversized, incomplete or concatenated receipt")
    else:
        if len(data) > 512_000:
            raise ValueError("receipt too large")
        decoded = data
    return json.loads(decoded.decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    report = audit(load_receipt(args.receipt))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
