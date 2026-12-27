"""EXP008 non-teacher baselines on supplied inputs (see
AMENDMENT_008_BASELINES.md). Train-only; no teacher, no fitting on
validation/test. Outputs aggregate metrics only when run as a
script; per-row predictions stay with the caller.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import split_of  # noqa: E402
from preflight import family_bucket  # noqa: E402

LINKERS = ("s", "e", "o", "a")
SPLIT_PENALTY = 2.0
LINKER_PENALTY = 0.8


def cohort_rows(rows, kind):
    """Split normalized rows into (train, test) for one cohort."""
    if kind == "recombination":
        return ([r for r in rows if r["split"] == "train"],
                [r for r in rows if r["split"] == "test"])
    train, test = [], []
    for row in rows:
        buckets = {family_bucket(lex) for lex in row["lexemes"]}
        if len(buckets) == 1:
            (train if next(iter(buckets)) == "train" else
             test if next(iter(buckets)) == "test" else []).append(row)
    return train, test


def build_dp_lexicon(train_rows):
    counts = Counter()
    for row in train_rows:
        counts[row["surface"]] += 1
        for lexeme in row["lexemes"]:
            counts[lexeme] += 1
    return {form: 1 + n for form, n in counts.items() if len(form) >= 2}


def dp_segment(word, lexicon):
    """Maximize sum(log1p(freq)) - split/linker penalties over pieces."""
    n = len(word)
    best = [None] * (n + 1)
    best[0] = (0.0, ())
    for end in range(1, n + 1):
        for start in range(end):
            if best[start] is None:
                continue
            piece = word[start:end]
            score, path = best[start]
            candidates = []
            if piece in lexicon:
                candidates.append((score + math.log1p(lexicon[piece]), path))
            for linker in LINKERS:
                if piece.endswith(linker) and piece[:-1] in lexicon:
                    candidates.append((
                        score + math.log1p(lexicon[piece[:-1]])
                        - LINKER_PENALTY, path))
            for cand_score, cand_path in candidates:
                total = cand_score - (SPLIT_PENALTY if path else 0.0)
                if best[end] is None or total > best[end][0]:
                    best[end] = (total, cand_path + (end,))
    if best[n] is None:
        return ()
    return tuple(p for p in best[n][1][:-1])


def train_sentencepiece(train_rows, model_type, vocab_size, workdir):
    import sentencepiece as spm
    corpus = os.path.join(workdir, f"corpus_{model_type}_{vocab_size}.txt")
    with open(corpus, "w", encoding="utf-8") as handle:
        for surface in sorted({r["surface"] for r in train_rows}):
            handle.write(surface + "\n")
    prefix = os.path.join(workdir, f"sp_{model_type}_{vocab_size}")
    spm.SentencePieceTrainer.train(
        input=corpus, model_prefix=prefix, model_type=model_type,
        vocab_size=vocab_size, character_coverage=1.0,
        input_sentence_size=100000, shuffle_input_sentence=False)
    model = spm.SentencePieceProcessor()
    model.load(prefix + ".model")
    return model


def sp_segment(model, word):
    pieces = model.encode_as_pieces(word)
    cuts, pos = [], 0
    for piece in pieces[:-1]:
        pos += len(piece.lstrip("▁"))
        cuts.append(pos)
    return tuple(cuts)


def train_morfessor(train_rows, workdir):
    import morfessor
    corpus = os.path.join(workdir, "morfessor_corpus.txt")
    with open(corpus, "w", encoding="utf-8") as handle:
        for surface, count in sorted(
                Counter(r["surface"] for r in train_rows).items()):
            handle.write(f"{count} {surface}\n")
    model = morfessor.BaselineModel()
    io = morfessor.MorfessorIO()
    model.load_data(list(io.read_corpus_list_file(corpus)))
    model.train_batch()
    return model


def morfessor_segment(model, word):
    parts = model.viterbi_segment(word)[0]
    cuts, pos = [], 0
    for part in parts[:-1]:
        pos += len(part)
        cuts.append(pos)
    return tuple(cuts)


def word_f1(gold, pred):
    if not gold and not pred:
        return 1.0
    tp = len(set(gold) & set(pred))
    if tp == 0:
        return 0.0
    precision, recall = tp / len(pred), tp / len(gold)
    return 2 * precision * recall / (precision + recall)


def evaluate(predict, test_rows):
    compounds = [r for r in test_rows if r["cohort"] == "compound"]
    simplex = [r for r in test_rows if r["cohort"] == "simplex"]
    derivations = [r for r in test_rows if r["cohort"] == "derivation"]
    f1s, exact = [], 0
    for row in compounds:
        pred = predict(row["surface"])
        f1s.append(word_f1(tuple(row["boundaries"]), pred))
        exact += pred == tuple(row["boundaries"])
    return {
        "n_compound": len(compounds), "n_simplex": len(simplex),
        "n_derivation": len(derivations),
        "macro_boundary_f1": sum(f1s) / len(f1s) if f1s else None,
        "exact_word_accuracy": exact / len(compounds) if compounds else None,
        "simplex_false_split": (sum(bool(predict(r["surface"]))
                                    for r in simplex) / len(simplex)
                                if simplex else None),
        "derivation_split": (sum(bool(predict(r["surface"]))
                                 for r in derivations) / len(derivations)
                             if derivations else None),
        "gt4_share": (sum(len(r["boundaries"]) >= 4 for r in compounds)
                      / len(compounds) if compounds else None),
    }


def run(rows):
    results = {}
    for kind in ("recombination", "root_disjoint"):
        train, test = cohort_rows(rows, kind)
        lexicon = build_dp_lexicon(train)
        with tempfile.TemporaryDirectory() as workdir:
            results[kind] = {
                "whole_word": evaluate(lambda w: (), test),
                "char_lexicon_dp": evaluate(
                    lambda w: dp_segment(w, lexicon), test),
            }
            for model_type in ("bpe", "unigram"):
                for vocab in (400, 800, 1600):
                    model = train_sentencepiece(train, model_type, vocab,
                                                workdir)
                    results[kind][f"sentencepiece_{model_type}_{vocab}"] = \
                        evaluate(lambda w, m=model: sp_segment(m, w), test)
            try:
                model = train_morfessor(train, workdir)
                results[kind]["morfessor_baseline"] = evaluate(
                    lambda w: morfessor_segment(model, w), test)
            except Exception as exc:  # optional dependency / fit failure
                results[kind]["morfessor_baseline"] = {
                    "not_run": type(exc).__name__}
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="gold JSONL")
    parser.add_argument("--out", required=True, help="aggregate JSON")
    args = parser.parse_args(argv)
    from exp063_runner import prepare
    raw = [json.loads(line) for line in open(args.input, encoding="utf-8")
           if line.strip()]
    train, eligible, _inventory = prepare(raw)
    results = run(train + eligible)
    with open(args.out, "x", encoding="utf-8") as handle:
        json.dump(results, handle, indent=1, ensure_ascii=False)
    print(json.dumps(results, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
