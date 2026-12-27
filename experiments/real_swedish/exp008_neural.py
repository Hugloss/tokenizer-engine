"""EXP008 neural supervised arm (see AMENDMENT_008_NEURAL.md).

ResidualSequenceEncoder over codepoints + linear gap head,
trained with segmentation_nll on train-bucket gold boundaries.
MAP decode (1-4 segments) evaluated with the shared metrics.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import torch
from torch import nn

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

from exp008_baselines import cohort_rows, evaluate  # noqa: E402
from tokenizer_engine.encoder import ResidualSequenceEncoder  # noqa: E402
from tokenizer_engine.neural import segment_pool, segmentation_nll  # noqa: E402

SEEDS = (11, 23, 37)
EPOCHS = 30
BATCH = 64
LR = 0.01
MAX_BOUNDARIES = 3  # allowed_counts (1..4) => at most 3 cuts


class GapModel(nn.Module):
    def __init__(self, vocab_size, width=32, depth=3):
        super().__init__()
        self.encoder = ResidualSequenceEncoder(vocab_size, width=width,
                                               depth=depth)
        self.head = nn.Linear(width, 1)

    def forward(self, token_ids):
        features, mask = self.encoder(token_ids)
        return features, mask, self.head(features).squeeze(-1)


def build_vocab(rows):
    chars = sorted({ch for row in rows for ch in row["surface"]})
    # 0 = padding, 1 = unseen codepoint (never confusable with padding).
    return {ch: i + 2 for i, ch in enumerate(chars)}


def encode_batch(rows, vocab, max_len):
    ids = torch.zeros(len(rows), max_len, dtype=torch.int64)
    targets = torch.zeros(len(rows), max_len, dtype=torch.bool)
    for i, row in enumerate(rows):
        for j, ch in enumerate(row["surface"]):
            ids[i, j] = vocab.get(ch, 1)
        for cut in row["boundaries"]:
            if 0 < cut < max_len:
                targets[i, cut] = True
    return ids, targets


def train_model(train_rows, seed):
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    vocab = build_vocab(train_rows)
    model = GapModel(len(vocab) + 2)  # padding + unseen
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    usable = [r for r in train_rows if len(r["boundaries"]) <= MAX_BOUNDARIES]
    excluded = len(train_rows) - len(usable)
    generator = torch.Generator().manual_seed(seed)
    for _epoch in range(EPOCHS):
        order = torch.randperm(len(usable), generator=generator).tolist()
        model.train()
        for start in range(0, len(order), BATCH):
            batch = [usable[i] for i in order[start:start + BATCH]]
            ids, targets = encode_batch(batch, vocab, max(len(r["surface"])
                                                          for r in batch))
            features, mask, gap_logits = model(ids)
            result = segment_pool(features, mask, gap_logits)
            loss = segmentation_nll(result, targets)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    return model, vocab, excluded


def predict(model, vocab, word):
    model.eval()
    ids = torch.tensor([[vocab.get(ch, 1) for ch in word]], dtype=torch.int64)
    with torch.no_grad():
        features, mask, gap_logits = model(ids)
        result = segment_pool(features, mask, gap_logits, decode=True)
    return result.map_boundaries[0]


def run(rows):
    results = {}
    for kind in ("recombination", "root_disjoint"):
        train, test = cohort_rows(rows, kind)
        arms = {}
        for seed in SEEDS:
            model, vocab, excluded = train_model(train, seed)
            arms[f"seed_{seed}"] = {
                "excluded_train_gt4": excluded,
                "test": evaluate(lambda w: predict(model, vocab, w), test),
            }
        results[kind] = arms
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
