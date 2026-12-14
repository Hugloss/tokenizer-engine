"""EXP005: frozen synthetic all-component representation comparison."""
import argparse
from collections import defaultdict
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import time
import torch
from torch import nn
from torch.nn import functional as F
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import sklearn
from tokenizer_engine.components import pool_components, paired_component_contrastive
from fixture import COUNTS, TRACKS, make_splits

ARMS = ("global", "ends", "all", "all_positive", "all_shuffled")
SEEDS = (11, 23, 37)


def encode(rows):
    n = max(len(r.text.encode("utf-8")) for r in rows)
    x = torch.zeros((len(rows), n), dtype=torch.long)
    cuts = torch.zeros_like(x, dtype=torch.bool)
    for i, row in enumerate(rows):
        data = row.text.encode("utf-8")
        x[i, :len(data)] = torch.tensor(list(data)) + 1
        for boundary in row.boundaries:
            cuts[i, len(row.text[:boundary].encode("utf-8"))] = True
    return x, torch.tensor([r.label for r in rows]), cuts


class Model(nn.Module):
    def __init__(self, arm):
        super().__init__()
        self.arm = arm
        self.embedding = nn.Embedding(257, 32, padding_idx=0)
        self.blocks = nn.ModuleList(nn.Conv1d(32, 32, 3, padding=1) for _ in range(2))
        self.head = nn.Sequential(nn.Linear(128, 64), nn.GELU(), nn.Linear(64, 12))

    def forward(self, x, boundaries):
        mask = x != 0
        h = self.embedding(x).transpose(1, 2)
        for block in self.blocks:
            h = (h + F.gelu(block(h))) * mask[:, None, :]
        h = h.transpose(1, 2)
        spans = pool_components(h, mask, boundaries, max_components=4)
        if self.arm.startswith("all"):
            values = spans.vectors
        else:
            values = h.new_zeros((len(h), 4, 32))
            if self.arm == "global":
                values[:, 0] = h.sum(1) / mask.sum(1, keepdim=True)
                values[:, 1] = h.masked_fill(~mask[..., None], -torch.inf).amax(1)
            else:
                values[:, 0] = spans.vectors[:, 0]
                values[:, 1] = spans.vectors[torch.arange(len(h)), spans.counts - 1]
        return self.head(values.flatten(1)), spans


def pair_indices(rows):
    members = defaultdict(list)
    for i, row in enumerate(rows):
        members[row.modifier].append(i)
    pairs = [indices[:2] for _, indices in sorted(members.items()) if len(indices) >= 2]
    return [a for a, _ in pairs], [b for _, b in pairs]


def summary(rows, guesses, losses):
    n = len(rows)
    correct = sum(int(r.label == g) for r, g in zip(rows, guesses))
    return {"n": n, "correct": correct, "accuracy": correct/n,
            "log_loss": math.fsum(losses)/n, "log_loss_sum": math.fsum(losses)}


def evaluate(splits, predict):
    result = {}
    for cohort, rows in splits.items():
        if cohort == "train":
            continue
        guesses, losses = [], []
        for start in range(0, len(rows), 64):
            g, l = predict(rows[start:start+64])
            guesses += g
            losses += l
        entry = summary(rows, guesses, losses)
        entry["by_component_count"] = {}
        for k in COUNTS:
            idx = [i for i, r in enumerate(rows) if len(r.components) == k]
            entry["by_component_count"][str(k)] = summary(
                [rows[i] for i in idx], [guesses[i] for i in idx], [losses[i] for i in idx])
        result[cohort] = entry
    return result


def fit_neural(arm, seed, splits):
    torch.manual_seed(seed)
    model = Model(arm)
    opt = torch.optim.AdamW(model.parameters(), lr=0.003)
    train = splits["train"]
    gen = torch.Generator().manual_seed(seed + 50000)
    paired_steps = pair_count = steps = 0
    losses = []
    start = time.perf_counter()
    for _ in range(20):
        model.train()
        total = 0.
        for idx in torch.randperm(len(train), generator=gen).split(64):
            rows = [train[i] for i in idx.tolist()]
            x, y, b = encode(rows)
            output, spans = model(x, b)
            loss = F.cross_entropy(output, y)
            if arm in ("all_positive", "all_shuffled"):
                a, z = pair_indices(rows)
                if len(a) >= 2:
                    right = spans.vectors[z, 0]
                    if arm == "all_shuffled":
                        right = right.roll(1, 0)
                    loss += 0.1 * paired_component_contrastive(spans.vectors[a, 0], right, 0.2)
                    paired_steps += 1
                    pair_count += len(a)
            if not torch.isfinite(loss):
                raise RuntimeError("nonfinite training loss")
            opt.zero_grad()
            loss.backward()
            opt.step()
            steps += 1
            total += float(loss.detach()) * len(rows)
        losses.append(total / len(train))
    elapsed = time.perf_counter() - start
    model.eval()
    def predict(rows):
        x, y, b = encode(rows)
        with torch.no_grad():
            output, _ = model(x, b)
            return output.argmax(1).tolist(), F.cross_entropy(output.double(), y, reduction="none").tolist()
    return {"arm": arm, "seed": seed, "epochs": 20, "optimizer_steps": steps,
            "parameters": sum(p.numel() for p in model.parameters()),
            "paired_steps": paired_steps, "training_pair_count": pair_count,
            "training_seconds": elapsed, "epoch_losses": losses,
            "metrics": evaluate(splits, predict)}


def fit_reference(splits):
    train = splits["train"]
    vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 5))
    classifier = LogisticRegression(max_iter=1000, random_state=0)
    classifier.fit(vec.fit_transform([r.text for r in train]), [r.label for r in train])
    ids = {int(label): i for i, label in enumerate(classifier.classes_)}
    def predict(rows):
        p = classifier.predict_proba(vec.transform([r.text for r in rows]))
        return classifier.classes_[p.argmax(1)].tolist(), [
            -math.log(float(p[i, ids[r.label]])) for i, r in enumerate(rows)]
    return {"arm": "char_tfidf_lr", "seed": 0, "training_rows": len(train),
            "converged": bool(max(classifier.n_iter_) < classifier.max_iter),
            "metrics": evaluate(splits, predict)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--track", choices=TRACKS, required=True)
    parser.add_argument("--arm", choices=(*ARMS, "char_tfidf_lr"), required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.seed not in SEEDS and not (args.arm == "char_tfidf_lr" and args.seed == 0):
        parser.error("only preregistered seeds are allowed")
    if args.arm == "char_tfidf_lr" and args.seed != 0:
        parser.error("reference fits once per track")
    if args.output.exists():
        parser.error("never overwrite a completed receipt")
    source_commit = os.environ.get("EXP005_SOURCE_COMMIT", "")
    if len(source_commit) != 40 or any(c not in "0123456789abcdef" for c in source_commit):
        raise RuntimeError("precommitted exact source SHA required")
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 2:
        raise RuntimeError("run on exactly two CPU cores")
    import tokenizer_engine.components as core
    paths = [Path(__file__), Path(__file__).with_name("fixture.py"), Path(core.__file__)]
    sources = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    splits = make_splits(args.track)
    fixture_hash = hashlib.sha256(json.dumps(
        {k: [asdict(r) for r in v] for k, v in splits.items()},
        sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    run = fit_reference(splits) if args.arm == "char_tfidf_lr" else fit_neural(args.arm, args.seed, splits)
    if sources != {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}:
        raise RuntimeError("source changed while fitting")
    receipt = {"experiment": "005", "synthetic_only": True, "track": args.track,
               "source_commit": source_commit, "source_sha256": sources,
               "fixture_sha256": fixture_hash, "cpu_affinity": affinity,
               "threads": torch.get_num_threads(), "python": platform.python_version(),
               "torch": torch.__version__, "sklearn": sklearn.__version__,
               "sizes": {k: len(v) for k, v in splits.items()}, "run": run}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, sort_keys=True, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"track": args.track, "arm": args.arm, "seed": args.seed,
                      "both_unseen": run["metrics"]["test_both"]["accuracy"]}), flush=True)


if __name__ == "__main__":
    main()
