"""Reusable residual sequence features for downstream text tasks.

The original research classifiers use a byte/character embedding plus three
residual Conv1d+GELU blocks. This standalone module exposes that *backbone*,
without classification categories, task heads, labels or trained weights.

`ResidualSequenceEncoder` uses padded symmetric convolutions and can access
future input symbols; it is not a causal or generative language-model
architecture. `CausalResidualSequenceEncoder` uses left padding only and
is future-mask invariant (see its property test). Research checkpoints
using the original task-specific module paths are not load-compatible
unless weights are explicitly mapped and independently verified.
"""

import torch
from torch import nn
from torch.nn import functional as F


class ResidualSequenceEncoder(nn.Module):
    """Return contextual per-position features and a padding mask.

    Callers own the vocabulary: for byte IDs, reserve 0 for padding and shift
    exact UTF-8 byte values 0..255 to neural token IDs 1..256.
    """

    def __init__(self, vocabulary_size: int, width: int = 32, depth: int = 3,
                 padding_idx: int = 0):
        super().__init__()
        if (type(vocabulary_size) is not int or type(width) is not int or
                type(depth) is not int or type(padding_idx) is not int or
                vocabulary_size < 2 or width < 1 or depth < 1 or
                not 0 <= padding_idx < vocabulary_size):
            raise ValueError("invalid encoder dimensions or padding index")
        self.padding_idx = padding_idx
        self.embedding = nn.Embedding(vocabulary_size, width, padding_idx=padding_idx)
        self.blocks = nn.ModuleList(nn.Conv1d(width, width, 3, padding=1) for _ in range(depth))

    def forward(self, token_ids: torch.Tensor):
        if (not isinstance(token_ids, torch.Tensor) or token_ids.ndim != 2 or
                token_ids.dtype not in (torch.int32, torch.int64)):
            raise ValueError("token IDs must be a two-dimensional integer tensor")
        mask = token_ids != self.padding_idx
        if token_ids.shape[0] == 0 or token_ids.shape[1] == 0 or not bool(mask.any(1).all()):
            raise ValueError("each encoded sequence must contain an input token")
        if not torch.equal(mask, torch.arange(token_ids.shape[1], device=token_ids.device)[None, :] < mask.sum(1, keepdim=True)):
            raise ValueError("padding must be a contiguous suffix")
        h = self.embedding(token_ids).transpose(1, 2)
        for block in self.blocks:
            h = (h + F.gelu(block(h))) * mask[:, None, :]
        return h.transpose(1, 2), mask


class CausalResidualSequenceEncoder(nn.Module):
    """Left-padded residual sequence features: position *i* sees only
    positions ≤ *i*.

    Same embedding/residual-block shape as ResidualSequenceEncoder,
    but each Conv1d uses left padding only (kernel 3, padding
    (2, 0)), so no future input symbol can influence a position.
    Parameter shapes match the noncausal encoder, but applying the same
    weights changes the receptive field and therefore the computation.
    """

    def __init__(self, vocabulary_size: int, width: int = 32, depth: int = 3,
                 padding_idx: int = 0):
        super().__init__()
        if (type(vocabulary_size) is not int or type(width) is not int or
                type(depth) is not int or type(padding_idx) is not int or
                vocabulary_size < 2 or width < 1 or depth < 1 or
                not 0 <= padding_idx < vocabulary_size):
            raise ValueError("invalid encoder dimensions or padding index")
        self.padding_idx = padding_idx
        self.embedding = nn.Embedding(vocabulary_size, width, padding_idx=padding_idx)
        self.blocks = nn.ModuleList(
            nn.Conv1d(width, width, 3, padding=0) for _ in range(depth))

    def forward(self, token_ids: torch.Tensor):
        if (not isinstance(token_ids, torch.Tensor) or token_ids.ndim != 2 or
                token_ids.dtype not in (torch.int32, torch.int64)):
            raise ValueError("token IDs must be a two-dimensional integer tensor")
        mask = token_ids != self.padding_idx
        if token_ids.shape[0] == 0 or token_ids.shape[1] == 0 or not bool(mask.any(1).all()):
            raise ValueError("each encoded sequence must contain an input token")
        if not torch.equal(mask, torch.arange(token_ids.shape[1], device=token_ids.device)[None, :] < mask.sum(1, keepdim=True)):
            raise ValueError("padding must be a contiguous suffix")
        h = self.embedding(token_ids).transpose(1, 2)
        for block in self.blocks:
            # Left-pad only (2 zeros on the left, none on the right) so
            # position i never sees inputs after i.
            h = (h + F.gelu(block(F.pad(h, (2, 0))))) * mask[:, None, :]
        return h.transpose(1, 2), mask
