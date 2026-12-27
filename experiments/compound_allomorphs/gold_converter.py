"""CoDeRooMor v.01 lemgram-view -> EXP063 runner JSONL conversion.

Implements AMENDMENT_063_SCHEMA.md (frozen 2026-12-27). Reads the
admitted original only in private local storage; writes the runner
JSONL shape ``{"surface", "segments", "cohort",
"case_insensitive_alignment"}`` plus an exclusion inventory. No
publisher rows are printed or committed by this module's tests,
which use fictional rows only.
"""
from __future__ import annotations

import argparse
import csv
import json
import unicodedata
from collections import Counter
from pathlib import Path

_KIND_MAP = {
    "r": "root",
    "p": "prefix",
    "s": "suffix",
    "i": "suffix",
    "f": "binding",
    "rs": "suffix",
}
_COHORTS = {"compound": "compound", "root_lexeme": "simplex",
            "derivation": "derivation"}


def convert_row(row: dict) -> tuple[dict | None, str | None]:
    """Return (converted row, None) or (None, exclusion reason)."""
    lemgram = row.get("Lemgram", "")
    if ".." not in lemgram:
        return None, "no_suffix"
    surface = lemgram.rsplit("..", 1)[0]
    if not unicodedata.is_normalized("NFC", surface):
        return None, "non_nfc"
    analysis, segmentation = row.get("Analysis", ""), row.get("Segmentation", "")
    if not analysis or not segmentation:
        return None, "empty_analysis"
    if "_" in surface:
        return None, "multiword"
    if "-" in surface:
        # Literal hyphens are not represented in Analysis forms.
        return None, "hyphenated"
    segments = []
    for part in analysis.split(", "):
        kind, sep, form = part.partition(":")
        if not sep or kind not in _KIND_MAP or not form:
            return None, "unknown_kind"
        segments.append({"form": form, "lexeme": form,
                         "kind": _KIND_MAP[kind]})
    if segmentation.split("-") != [s["form"] for s in segments]:
        return None, "segmentation_mismatch"
    cohort = _COHORTS.get(row.get("WordForm", ""))
    if cohort is None:
        # Inventories may be printed. Never echo arbitrary source fields.
        category = row.get("WordForm") or "empty"
        if category not in {"lexicalized_form", "unknown", "abbreviation", "empty"}:
            category = "other"
        return None, f"wordform_{category}"
    if cohort == "compound" and sum(
            s["kind"] == "root" for s in segments) < 2:
        return None, "compound_lt_2_roots"
    return {"surface": surface, "segments": segments, "cohort": cohort,
            "case_insensitive_alignment": True}, None


def convert_csv(input_path, output_path, inventory_path=None):
    """Convert one lemgram-view CSV; return the inventory Counter."""
    inventory = Counter()
    with open(input_path, encoding="utf-8-sig", newline="") as handle, \
            open(output_path, "w", encoding="utf-8") as out:
        for row in csv.DictReader(handle):
            inventory["input_rows"] += 1
            converted, reason = convert_row(row)
            if converted is None:
                inventory[f"excluded_{reason}"] += 1
            else:
                inventory["converted"] += 1
                out.write(json.dumps(converted, ensure_ascii=False) + "\n")
    if inventory_path:
        with open(inventory_path, "w", encoding="utf-8") as handle:
            json.dump(dict(sorted(inventory.items())), handle, indent=1)
    return inventory


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="admitted lemgram CSV")
    parser.add_argument("--out", required=True, help="runner JSONL output")
    parser.add_argument("--inventory", help="optional inventory JSON output")
    args = parser.parse_args(argv)
    inventory = convert_csv(Path(args.input), Path(args.out), args.inventory)
    print(json.dumps(dict(sorted(inventory.items())), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
