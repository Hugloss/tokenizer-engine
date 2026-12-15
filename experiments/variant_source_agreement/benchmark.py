"""Same stored baseline scores; experimental label guards only in this study."""
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import sys
import unicodedata

from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from tokenizer_engine.variant_retrieval import VariantRetrievalIndex
from tokenizer_engine.variant_source_support import VariantSourceSupportIndex
from fixture import TRAIN, EVALUATION

MODES = ("ungated", "exact_agreement", "all_agreement")


def check_splits():
    ids, sets = set(), set()
    for r in TRAIN + EVALUATION:
        signature = (r.domain, tuple(sorted({(t.kind, t.surface if t.kind == "literal" else
                                                   unicodedata.normalize("NFC", t.surface.casefold()))
                                              for t in r.tokens})))
        if r.id in ids or signature in sets:
            raise ValueError("duplicate or overlapping typed source row")
        ids.add(r.id)
        sets.add(signature)
    for domain in {r.domain for r in TRAIN}:
        labels = {r.label for r in TRAIN if r.domain == domain}
        if len(labels) < 3 or None in labels or any(
            r.domain == domain and r.label is not None and r.label not in labels
            for r in EVALUATION
        ):
            raise ValueError("unsupported label")


def guard(baseline, groups, exact_only):
    available = [set(g["labels"]) for g in groups if g["labels"] and
                 (not exact_only or g["kind"] == "exact")]
    if len(available) < 2:
        return baseline, "fewer_than_two_sources", None
    supported = set.intersection(*available)
    if not supported:
        return None, "conflicting_sources", ()
    if baseline is not None and baseline not in supported:
        return None, "winner_outside_intersection", tuple(sorted(supported))
    return baseline, "agreement", tuple(sorted(supported))


def summary(rows, mode):
    clear = [r for r in rows if r["label"] is not None]
    ambiguous = [r for r in rows if r["label"] is None]
    def correct(r):
        return r["arms"][mode]["predicted"] == r["label"]
    by = {p: {"correct": sum(correct(r) for r in rows if r["phenomenon"] == p),
              "total": sum(r["phenomenon"] == p for r in rows)}
          for p in sorted({r["phenomenon"] for r in rows})}
    return dict(rows=len(rows), correct=sum(correct(r) for r in rows),
                answerable_rows=len(clear), answerable_correct=sum(correct(r) for r in clear),
                answerable_covered=sum(r["arms"][mode]["predicted"] is not None for r in clear),
                abstention_rows=len(ambiguous), abstention_correct=sum(correct(r) for r in ambiguous),
                corrected_vs_ungated=sum(correct(r) and r["arms"]["ungated"]["predicted"] != r["label"] for r in rows),
                regressed_vs_ungated=sum(not correct(r) and r["arms"]["ungated"]["predicted"] == r["label"] for r in rows),
                by_phenomenon=by,
                reason_counts=dict(sorted(Counter(r["arms"][mode]["reason"] for r in rows).items())))


def measure():
    check_splits()
    reports, all_rows = {}, []
    for domain in sorted({r.domain for r in TRAIN}):
        train = tuple(r for r in TRAIN if r.domain == domain)
        index = VariantRetrievalIndex((r.tokens for r in train), key_builder=swedish_ascii_variant_keys)
        support = VariantSourceSupportIndex(index)
        rows = []
        for example in (r for r in EVALUATION if r.domain == domain):
            prepared = support.prepare_query(example.tokens)
            scores = {}
            doc_scores = []
            for n, doc in enumerate(train):
                score = index.score(prepared.query, n, mode="ungated")
                scores[doc.label] = max(score.score, scores.get(doc.label, 0.0))
                doc_scores.append([doc.id, score.score, score.exact_score, score.variant_score])
            ranked = sorted(scores.items(), key=lambda p: (-p[1], p[0]))
            baseline = (ranked[0][0] if ranked and ranked[0][1] > 0
                        and (len(ranked) == 1 or ranked[0][1] - ranked[1][1] > 1e-12) else None)
            groups = [{**asdict(g), "labels": sorted({train[n].label for n in g.document_indices})}
                      for g in prepared.groups]
            arms = {"ungated": {"predicted": baseline, "reason": "unique_score" if baseline else "zero_or_tie"}}
            for mode in MODES[1:]:
                pred, reason, intersection = guard(baseline, groups, mode == "exact_agreement")
                arms[mode] = dict(predicted=pred, reason=reason, intersection=intersection)
            rows.append(dict(id=example.id, domain=domain, label=example.label,
                             phenomenon=example.phenomenon, tokens=[asdict(t) for t in example.tokens],
                             groups=groups, omissions=[asdict(o) for o in prepared.omissions],
                             ranked=ranked, doc_scores=doc_scores, arms=arms))
        reports[domain] = dict(train_n=len(train), vocabulary_n=len(index.idf_weights),
                               modes={mode: summary(rows, mode) for mode in MODES})
        all_rows.extend(rows)
    return dict(experiment="EXP055", scope="authored_guard_tradeoff_not_real_classification",
                doc_score_fields=["id", "score", "exact_score", "variant_score"],
                domains=reports, rows=all_rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: benchmark.py OUTPUT.json")
    Path(sys.argv[1]).write_text(json.dumps(measure(), ensure_ascii=False, separators=(",", ":")) + "\n",
                                encoding="utf-8")
