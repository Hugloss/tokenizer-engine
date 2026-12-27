"""E2 benchmark: correction accuracy, false-correction rate,
identifier preservation on frozen authored fixtures."""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from tokenizer_engine.correction import correct_text, correct_word  # noqa: E402
from experiments.correction_guard.cases import ALIASES, CORRECT, CORRECTABLE, HEURISTIC_ONLY, PROTECTED, SUPPLEMENTARY, TEXTS, VOCABULARY  # noqa: E402
from tokenizer_engine.identifiers import find_identifiers  # noqa: E402
from tokenizer_engine.spelling_variants import SpellingVariantIndex, swedish_variant_keys  # noqa: E402


def _index():
    return SpellingVariantIndex(VOCABULARY, reviewed_aliases=ALIASES,
                                key_builder=swedish_variant_keys)


def preserved_identifiers(index, text):
    before = [s.surface for s in find_identifiers(text)]
    after = [s.surface for s in find_identifiers(correct_text(index, text))]
    return sum(a == b for a, b in zip(before, after)), len(before)


def run():
    index = _index()
    correct = sum(correct_word(index, q).corrected == expected
                  for q, expected in CORRECTABLE)
    false_corrections = sum(correct_word(index, w).changed for w in CORRECT)
    abstentions = sum(not correct_word(index, q).changed
                      for q in HEURISTIC_ONLY)
    preserved, total = 0, 0
    for text in TEXTS:
        hits, n = preserved_identifiers(index, text)
        preserved += hits
        total += n
    extra_changes = sum(correct_word(index, w).changed for w in SUPPLEMENTARY)
    unsafe = sum(bool(lookup.candidates) and lookup.candidates[0].form != w
                 for w in SUPPLEMENTARY + HEURISTIC_ONLY
                 for lookup in [index.lookup(w)])
    protected = [correct_text(index, text) for text in PROTECTED]
    expected = ["Reservdelsverkstad SKF-6205 M12x1.5",
                "Örnar m8 https://example.invalid/ÖRNAR ÖRNAR@example.invalid"]
    return {
        "correction_accuracy": correct / len(CORRECTABLE),
        "correction_n": len(CORRECTABLE),
        "false_correction_rate": false_corrections / len(CORRECT),
        "false_correction_n": len(CORRECT),
        "heuristic_abstention_rate": abstentions / len(HEURISTIC_ONLY),
        "identifier_preservation": preserved / total if total else None,
        "identifier_n": total,
        "supplementary_n": len(SUPPLEMENTARY),
        "supplementary_changes": extra_changes,
        "unsafe_first_candidate_changes": unsafe,
        "unsafe_first_candidate_n": len(SUPPLEMENTARY + HEURISTIC_ONLY),
        "protected_texts_exact": protected == expected,
        "followup_guard_pass": (protected == expected and not extra_changes
                                and abstentions == len(HEURISTIC_ONLY)),
    }


def main():
    print(json.dumps(run(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
