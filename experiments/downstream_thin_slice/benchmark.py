"""G2 benchmark: whole-word baseline vs contract-span head lookup."""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from experiments.downstream_thin_slice.fixture import LEXICON, TEST, TRAIN  # noqa: E402
from tokenizer_engine.compounds import CompoundTokenizer  # noqa: E402


def whole_word_predict(mapping, surface):
    return mapping.get(surface)


def _head(tokenizer, surface):
    _source, decision = tokenizer.decide_contract(surface)
    if decision.status == "abstained" or not decision.suggested.annotations:
        return None
    return decision.suggested.annotations[-1].label


def learn_heads(tokenizer, train):
    mapping = {}
    for surface, label in train:
        head = _head(tokenizer, surface)
        if head is not None and mapping.setdefault(head, label) != label:
            raise ValueError("conflicting training labels for head")
    return mapping


def contract_predict(tokenizer, surface, mapping):
    return mapping.get(_head(tokenizer, surface))


def _score(predict, rows):
    covered = correct = 0
    for surface, gold in rows:
        prediction = predict(surface)
        if prediction is not None:
            covered += 1
            correct += prediction == gold
    return {"accuracy_on_covered": correct / covered if covered else None,
            "coverage": covered / len(rows), "accuracy": correct / len(rows),
            "correct": correct, "covered": covered, "n": len(rows)}


def run():
    tokenizer = CompoundTokenizer(LEXICON, allow_s=True)
    whole_map = dict(TRAIN)
    mapping = learn_heads(tokenizer, TRAIN)
    return {
        "whole_word": _score(lambda s: whole_word_predict(whole_map, s), TEST),
        "contract_spans": _score(
            lambda s: contract_predict(tokenizer, s, mapping), TEST),
    }


def main():
    print(json.dumps(run(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
