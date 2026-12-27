"""D2/D3 benchmark: selective vs unconditional expansion."""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from tokenizer_engine.expansion import expand, expand_unconditional_baseline  # noqa: E402
from experiments.lexicon_expansion.fixture import LEXICON_TSV, PAIR_AUDIT, PAIR_TSV, QUERIES  # noqa: E402
from tokenizer_engine.lexicon_ingestion import ingest_tsv  # noqa: E402


def metrics(cases):
    hits = additions = expected = negatives = false = 0
    precision, recall = [], []
    for predicted, gold in cases:
        pred, want = set(predicted[1:]), set(gold[1:])
        tp = len(pred & want)
        hits += tp
        additions += len(pred)
        expected += len(want)
        precision.append(tp / len(pred) if pred else 1.0)
        recall.append(tp / len(want) if want else 1.0)
        if not want:
            negatives += 1
            false += bool(pred)
    return {
        "precision": sum(precision) / len(cases),
        "recall": sum(recall) / len(cases),
        "micro_precision": hits / additions if additions else None,
        "micro_recall": hits / expected if expected else None,
        "negative_queries": negatives,
        "false_expansions": false,
        "false_expansion_rate": false / negatives if negatives else None,
        "negative_abstention_rate": (negatives - false) / negatives if negatives else None,
    }


def pair_audit():
    relations, _ = ingest_tsv(PAIR_TSV)
    covered = hits = predictions = expected = errors = 0
    for source, target, context, eligible in PAIR_AUDIT:
        covered += any(r.source == source and r.target == target for r in relations.relations)
        predicted = target in relations.expansion_targets(source, context=context)
        predictions += predicted
        expected += eligible
        hits += predicted and eligible
        errors += predicted and not eligible
    return {"pairs": len(PAIR_AUDIT), "asserted_pair_coverage": covered / len(PAIR_AUDIT),
            "precision": hits / predictions if predictions else None,
            "recall": hits / expected, "false_expansions": errors,
            "false_expansion_rate": errors / (len(PAIR_AUDIT) - expected)}


def run():
    relations, report = ingest_tsv(LEXICON_TSV)
    selective, unconditional = [], []
    for term, context, sense_id, gold in QUERIES:
        decision = expand(relations, term, context=context, sense_id=sense_id)
        selective.append((decision.expanded, gold))
        unconditional.append((expand_unconditional_baseline(relations, term), gold))
    return {
        "ingestion": {"rows": report.rows, "relations": report.relations,
                      "duplicates_removed": report.duplicates_removed,
                      "by_kind": dict(report.by_kind)},
        "selective": metrics(selective),
        "unconditional": metrics(unconditional),
        "pair_audit": pair_audit(),
    }


def main():
    print(json.dumps(run(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
