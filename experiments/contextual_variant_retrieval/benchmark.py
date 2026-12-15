"""Fixed train-only, max-per-label retrieval diagnostic, no private labels."""
from collections import Counter
import json
from pathlib import Path
import sys
import unicodedata
from dataclasses import asdict

from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from tokenizer_engine.variant_retrieval import VariantRetrievalIndex
from fixture import TRAIN, EVALUATION

MODES = ("exact", "ungated", "contextual")


def check_splits():
    ids = set()
    sequences = set()
    domains = {r.domain for r in TRAIN}
    for rows in (TRAIN, EVALUATION):
        for row in rows:
            signature = (row.domain, tuple(sorted({(t.kind, t.surface if t.kind == "literal" else
                                                   unicodedata.normalize("NFC", t.surface.casefold()))
                                              for t in row.tokens})))
            if row.id in ids or signature in sequences:
                raise ValueError("duplicate or overlapping source row")
            ids.add(row.id)
            sequences.add(signature)
            if row.domain not in domains:
                raise ValueError("unknown domain")
    for d in domains:
        labels = {r.label for r in TRAIN if r.domain == d}
        if None in labels or len(labels) < 3 or any(
            r.domain == d and r.label is not None and r.label not in labels
            for r in EVALUATION
        ):
            raise ValueError("unsupported label")


def predict(index, q, train, mode):
    scores = {}
    per_doc = []
    for doc_index, row in enumerate(train):
        result = index.score(q, doc_index, mode=mode)
        scores[row.label] = max(result.score, scores.get(row.label, 0.0))
        per_doc.append([row.id, result.score, result.exact_score, result.variant_score,
                        result.exact_matches, [asdict(m) for m in result.variant_matches],
                        result.variant_enabled])
    ranked = sorted(scores.items(), key=lambda p: (-p[1], p[0]))
    choice = (ranked[0][0] if ranked and ranked[0][1] > 0
              and (len(ranked) == 1 or ranked[0][1] - ranked[1][1] > 1e-12)
              else None)
    return dict(predicted=choice, ranked=ranked, documents=per_doc)


def summarize(rows, mode):
    clear = [r for r in rows if r["label"] is not None]
    ambiguous = [r for r in rows if r["label"] is None]
    def correct(r):
        return r["arms"][mode]["predicted"] == r["label"]
    per_label = []
    for label in sorted({r["label"] for r in clear}):
        subset = [r for r in clear if r["label"] == label]
        per_label.append(sum(correct(r) for r in subset) / len(subset))
    errors = Counter(r["phenomenon"] for r in rows if not correct(r))
    by_phenomenon = {
        label: {"correct": sum(correct(r) for r in rows if r["phenomenon"] == label),
                "total": sum(r["phenomenon"] == label for r in rows)}
        for label in sorted({r["phenomenon"] for r in rows})
    }
    return dict(rows=len(rows), correct=sum(correct(r) for r in rows),
                accuracy=sum(correct(r) for r in rows) / len(rows),
                answerable_rows=len(clear), answerable_correct=sum(correct(r) for r in clear),
                answerable_covered=sum(r["arms"][mode]["predicted"] is not None for r in clear),
                macro_top1=sum(per_label)/len(per_label),
                abstention_rows=len(ambiguous), abstention_correct=sum(correct(r) for r in ambiguous),
                errors_by_phenomenon=dict(sorted(errors.items())), by_phenomenon=by_phenomenon,
                changed_vs_exact=sum(r["arms"][mode]["predicted"] != r["arms"]["exact"]["predicted"] for r in rows),
                corrected_vs_exact=sum(correct(r) and r["arms"]["exact"]["predicted"] != r["label"] for r in rows),
                regressed_vs_exact=sum(not correct(r) and r["arms"]["exact"]["predicted"] == r["label"] for r in rows))


def measure():
    check_splits()
    all_rows = []
    reports = {}
    for domain in sorted({r.domain for r in TRAIN}):
        train = tuple(r for r in TRAIN if r.domain == domain)
        index = VariantRetrievalIndex((r.tokens for r in train), key_builder=swedish_ascii_variant_keys)
        rows = []
        for example in (r for r in EVALUATION if r.domain == domain):
            q = index.prepare_query(example.tokens)
            rows.append(dict(id=example.id, domain=domain, label=example.label,
                             phenomenon=example.phenomenon,
                             tokens=[asdict(t) for t in example.tokens],
                             exact_terms=sorted(q.exact_terms),
                             groups=[asdict(group) for group in q.groups],
                             arms={mode: predict(index, q, train, mode) for mode in MODES}))
        reports[domain] = dict(train_n=len(train), vocabulary_n=len(index.idf_weights),
                               modes={mode: summarize(rows, mode) for mode in MODES})
        all_rows.extend(rows)
    return dict(experiment="EXP054", scope="authored_train_only_retrieval_not_real_classification",
                domains=reports, document_fields=["id", "score", "exact_score", "variant_score", "exact_matches", "variant_matches", "variant_enabled"], rows=all_rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: benchmark.py OUTPUT.json")
    Path(sys.argv[1]).write_text(json.dumps(measure(), ensure_ascii=False, separators=(",", ":")) + "\n",
                                encoding="utf-8")
