"""Legacy two-segment pooling algorithms extracted from frozen synthetic studies.

This module collects the *reusable mathematical routines* of the original
character pooling and hybrid experiments. No classification label inventories,
heads, trained weights or synthetic fixture data are imported here.

The extraction preserves original function bodies at classification-engine
commit 91ce0666112effdcd54d5229d467a985af60d63e. The old fixed/dynamic hard router uses straight-through
softmax gradients; the soft router takes an exact expectation of first/last
chunk means and does not marginalize the downstream classifier's likelihood.
For new variable-count studies, prefer tokenizer_engine.neural.segment_pool.
"""

import torch
from torch.nn import functional as F


def segment_weights(logits, mask, mode):
    """Exactly two nonempty contiguous chunks, with a learned split position."""
    lengths = mask.sum(1)
    if (lengths < 2).any():
        raise ValueError("need at least two characters")
    pos = torch.arange(mask.shape[1], device=mask.device)
    valid = (pos > 0) & (pos < lengths[:, None])
    scores = logits.masked_fill(~valid, -torch.inf)
    split = lengths // 2 if mode == "fixed" else scores.argmax(1)
    hard = F.one_hot(split, num_classes=mask.shape[1]).to(logits.dtype)
    if mode != "fixed":
        prob = scores.softmax(1)
        hard = hard + (prob - prob.detach())
    left = (1 - hard.cumsum(1)) * mask
    right = mask.to(left.dtype) - left
    return torch.stack((left, right), dim=1), scores, split


def candidate_means(h, mask):
    """Mean of each nonempty left/right chunk at every possible split in O(n*d)."""
    length = mask.sum(1, keepdim=True)
    if (length < 2).any():
        raise ValueError("need two characters")
    pos = torch.arange(h.shape[1], device=h.device)[None, :]
    valid = (pos > 0) & (pos < length)
    prefix = (h * mask[..., None]).cumsum(1)
    left_sum = F.pad(prefix[:, :-1], (0, 0, 1, 0))
    left = left_sum / pos.clamp_min(1)[..., None]
    right = (prefix[:, -1:] - left_sum) / (length - pos).clamp_min(1)[..., None]
    return torch.cat((left, right), dim=-1), valid


def pool(h, mask, logits, routing, fusion):
    means, valid = candidate_means(h, mask)
    scores = logits.masked_fill(~valid, -torch.inf)
    p = scores.softmax(1)
    split = scores.argmax(1)
    if routing == "hard":
        one = F.one_hot(split, num_classes=h.shape[1]).to(p.dtype)
        p = one + (p - p.detach())
    elif routing != "soft":
        raise ValueError("unknown routing")
    result = (p[..., None] * means).sum(1)
    if fusion:
        mean = (h * mask[..., None]).sum(1) / mask.sum(1, keepdim=True)
        maximum = h.masked_fill(~mask[..., None], -torch.inf).amax(1)
        result = (result + torch.cat((mean, maximum), dim=1)) / (2 ** 0.5)
    return result, scores, split
