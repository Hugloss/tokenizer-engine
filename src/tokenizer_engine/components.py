"""Task-neutral component representations with complete observed boundaries.

This module deliberately does not *predict* boundaries or component meaning.
It pools all components of an externally supplied segmentation, unlike the
first/last-only representation in the separate additive-gap marginal engine.
Use boundary scores from a model and decode them separately at inference.
"""

from dataclasses import dataclass

import torch
from torch import Tensor
from torch.nn import functional as F


@dataclass(frozen=True)
class ComponentPooling:
    """Padded component means and lengths; unused components contain zeros."""

    vectors: Tensor           # [batch, max_components, width]
    valid: Tensor             # [batch, max_components], boolean
    lengths: Tensor           # [batch, max_components], token/byte counts
    counts: Tensor            # [batch], number of components


def pool_components(features: Tensor, mask: Tensor, boundaries: Tensor,
                    max_components: int = 4) -> ComponentPooling:
    """Mean-pool *every* externally segmented contiguous component.

    Each ``boundaries[b, i]`` means a new component starts BEFORE position i.
    Index 0 and padding cannot be boundaries. All true positions of ``mask``
    must form a nonempty prefix. The operation has O(batch*length*width)
    arithmetic, is differentiable with respect to features, and never reads
    values from padding. It does NOT train a segmentation or meaning model.

    Offsets refer to input *items*, which may be bytes rather than Unicode
    code points. A caller using bytes is responsible for admitting UTF-8
    codepoint-aligned boundaries when that guarantee matters.
    """
    if type(max_components) is not int or not 1 <= max_components <= 64:
        raise ValueError("max_components must be a plain integer in 1..64")
    if not all(isinstance(value, Tensor) for value in (features, mask, boundaries)):
        raise TypeError("features, mask and boundaries must be tensors")
    if features.ndim != 3 or not all(features.shape):
        raise ValueError("features must be a nonempty [batch, length, width] tensor")
    batch, n, width = features.shape
    if (mask.shape != (batch, n) or boundaries.shape != mask.shape or
            mask.dtype != torch.bool or boundaries.dtype != torch.bool or
            mask.device != features.device or boundaries.device != features.device):
        raise ValueError("mask and boundaries must be boolean and match features")
    if features.dtype not in (torch.float32, torch.float64):
        raise ValueError("features must be float32 or float64")
    positions = torch.arange(n, device=features.device)[None, :]
    lengths = mask.long().sum(1)
    if not bool((lengths > 0).all()) or not torch.equal(mask, positions < lengths[:, None]):
        raise ValueError("mask must contain nonempty contiguous prefixes")
    if bool((boundaries & ~(mask & (positions > 0))).any()):
        raise ValueError("boundaries must be valid internal gaps")
    if not bool(torch.isfinite(features).logical_or(~mask[..., None]).all()):
        raise ValueError("valid features must be finite")
    counts = boundaries.long().sum(1) + 1
    if bool((counts > max_components).any()):
        raise ValueError("too many components for max_components")

    component_index = boundaries.long().cumsum(1)
    # Masked-out positions use index zero, so all scatter indices are valid
    # even when a sequence has max_components segments.
    component_index = torch.where(mask, component_index, torch.zeros_like(component_index))
    sums = torch.zeros((batch, max_components, width), device=features.device,
                       dtype=features.dtype)
    sums = sums.scatter_add(1, component_index[..., None].expand(-1, -1, width),
                            torch.where(mask[..., None], features,
                                        torch.zeros_like(features)))
    spans = torch.zeros((batch, max_components), device=features.device,
                        dtype=features.dtype)
    spans = spans.scatter_add(1, component_index, mask.to(features.dtype))
    vectors = sums / spans.clamp_min(1)[..., None]
    valid = spans > 0
    return ComponentPooling(vectors=vectors, valid=valid, lengths=spans.long(),
                            counts=counts)


def paired_component_contrastive(left: Tensor, right: Tensor,
                                 temperature: float = 0.2) -> Tensor:
    """Symmetric InfoNCE for externally paired *training-only* components.

    Row i in ``left`` and ``right`` must represent the same component in
    different contexts; every other row must have a DIFFERENT identity.
    Pair construction, rights, identity deduplication and data splitting
    are consumer responsibilities. No dataset or class labels live here.
    Returns a loss, not an assurance of semantic similarity or transfer.
    """
    if not isinstance(left, Tensor) or not isinstance(right, Tensor):
        raise TypeError("paired components must be tensors")
    if (left.ndim != 2 or right.shape != left.shape or left.shape[0] < 2 or
            left.shape[1] < 1 or left.device != right.device or
            left.dtype not in (torch.float32, torch.float64) or
            left.dtype != right.dtype):
        raise ValueError("pairs must have equal [batch>=2, width>=1] floating shape")
    if (type(temperature) not in (float, int) or type(temperature) is bool or
            not (0.01 <= temperature <= 10)):
        raise ValueError("temperature must be finite and in [0.01, 10]")
    if not bool(torch.isfinite(left).all() and torch.isfinite(right).all()):
        raise ValueError("paired representations must be finite")
    a = F.normalize(left, dim=-1)
    b = F.normalize(right, dim=-1)
    logits = (a @ b.T) / temperature
    target = torch.arange(len(left), device=left.device)
    return (F.cross_entropy(logits, target) + F.cross_entropy(logits.T, target)) / 2
