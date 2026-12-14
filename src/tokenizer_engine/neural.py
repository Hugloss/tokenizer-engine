"""Exact additive-boundary segmentation and first/last-span pooling.

This is a noncausal research primitive, not a discrete learned-vocabulary
tokenizer or a full semi-Markov model with arbitrary span potentials. For a
sequence of length n and an internal-boundary set S, its unnormalized score is

    sum(gap_logits[i] for i in S) - log(comb(n - 1, len(S))).

Only partitions whose count len(S)+1 is in allowed_counts are admitted. The
combinatorial correction gives equal probability to each feasible count at
zero logits. It does not give equal probability to each individual partition.

The representation is E[first_span_mean] concatenated with E[last_span_mean].
Taking a nonlinear classifier after this expectation is NOT marginalizing
the classifier's probabilities over segmentations. Interior spans affect the
contextual input features and boundary distribution, but are not separately
represented in this fixed-width pooling operation.
"""

from dataclasses import dataclass, field
import math

import torch
from torch import Tensor


@dataclass
class SegmentationResult:
    pooled: Tensor
    count_probs: Tensor
    boundary_probs: Tensor
    log_partition: Tensor
    map_boundaries: tuple[tuple[int, ...], ...] | None = None
    map_counts: Tensor | None = None
    _gap_logits: Tensor = field(repr=False, default=None)
    _valid_gaps: Tensor = field(repr=False, default=None)
    _log_combinations: Tensor = field(repr=False, default=None)
    _allowed_counts: tuple[int, ...] = field(repr=False, default=())


def _counts(allowed_counts: tuple[int, ...]) -> tuple[int, ...]:
    if type(allowed_counts) not in (tuple, list) or not allowed_counts:
        raise ValueError("allowed_counts must be a nonempty tuple or list")
    if any(type(k) is not int or not 1 <= k <= 4 for k in allowed_counts):
        raise ValueError("allowed segment counts must be integers in 1..4")
    if len(set(allowed_counts)) != len(allowed_counts):
        raise ValueError("allowed segment counts must be distinct")
    return tuple(sorted(allowed_counts))


def _validate(features: Tensor, mask: Tensor, gap_logits: Tensor,
              counts: tuple[int, ...]) -> tuple[Tensor, Tensor]:
    if not all(isinstance(value, Tensor) for value in (features, mask, gap_logits)):
        raise TypeError("features, mask and gap_logits must be tensors")
    if features.ndim != 3 or any(size == 0 for size in features.shape):
        raise ValueError("features must have nonempty shape [batch, length, width]")
    if mask.shape != features.shape[:2] or gap_logits.shape != mask.shape:
        raise ValueError("mask and gap_logits must match the first two feature dimensions")
    if mask.dtype != torch.bool:
        raise ValueError("mask must have boolean dtype")
    if features.dtype not in (torch.float32, torch.float64) or gap_logits.dtype != features.dtype:
        raise ValueError("features and gap_logits must share float32 or float64 dtype")
    if mask.device != features.device or gap_logits.device != features.device:
        raise ValueError("features, mask and gap_logits must share a device")
    lengths = mask.sum(1)
    positions = torch.arange(mask.shape[1], device=mask.device)[None, :]
    if bool((lengths == 0).any()) or not torch.equal(mask, positions < lengths[:, None]):
        raise ValueError("each mask row must be a nonempty contiguous prefix")
    if bool((lengths < counts[0]).any()):
        raise ValueError("each sequence must admit at least one allowed segment count")
    valid_gaps = mask & (positions > 0)
    if not bool((torch.isfinite(features) | ~mask[..., None]).all()):
        raise ValueError("valid features must be finite")
    if not bool((torch.isfinite(gap_logits) | ~valid_gaps).all()):
        raise ValueError("valid gap logits must be finite")
    # At most three boundary scores are added. Reject values whose additions
    # could overflow instead of silently turning an available path impossible.
    bound = torch.finfo(gap_logits.dtype).max / 16
    if bool((gap_logits.masked_select(valid_gaps).abs() > bound).any()):
        raise ValueError("gap logits exceed the supported numerical range")
    return lengths, valid_gaps


def _prefix_subsets(gaps: Tensor, max_selected: int) -> list[Tensor]:
    """Log elementary-symmetric sums for every prefix, in O(K*B*N).

    table[r][:, j] sums all r-element subsets of the first j gaps. Padding
    gaps are finite dummy values: every recurrence slice is reachable, and
    consumers subsequently gather only prefixes of each actual sequence.
    This avoids differentiating logcumsumexp over all-negative-infinity states.
    """
    batch, width = gaps.shape
    tables = [gaps.new_zeros((batch, width + 1))]
    for selected in range(1, max_selected + 1):
        if selected > width:
            tables.append(gaps.new_full((batch, width + 1), -torch.inf))
            continue
        candidates = gaps[:, selected - 1:] + tables[-1][:, selected - 1:width]
        reachable = torch.logcumsumexp(candidates, dim=1)
        tables.append(torch.cat((gaps.new_full((batch, selected), -torch.inf), reachable), 1))
    return tables


def _logsumexp(values: Tensor, dim: int) -> Tensor:
    """Log sum with a gradient-safe constant for wholly impossible states."""
    available = (~torch.isneginf(values)).any(dim=dim, keepdim=True)
    safe_values = torch.where(available, values, torch.zeros_like(values))
    reduced = torch.logsumexp(safe_values, dim=dim)
    return torch.where(available.squeeze(dim), reduced, torch.full_like(reduced, -torch.inf))


def segment_pool(features: Tensor, mask: Tensor, gap_logits: Tensor,
                 allowed_counts: tuple[int, ...] = (1, 2, 3, 4), *,
                 decode: bool = False) -> SegmentationResult:
    """Return exact count/gap marginals and expected first/last-span means.

    features is [B,N,D], mask is a nonempty prefix mask [B,N], and gap_logits
    is [B,N]. Index i represents the boundary BEFORE item i; index 0 and
    padded positions are ignored. Input items may be bytes or characters.

    count_probs[:,k] is the probability of k segments (slot 0 is zero), and
    boundary_probs[:,i] is the marginal probability of a boundary before i.
    Optional MAP decoding chooses the single best JOINT partition, which can
    have a different count from argmax(count_probs). Ties prefer fewer segments
    and then earlier boundaries. Its tuples contain boundary indices only.

    The probability DP is O(B*K^2*N), K<=4; pooling adds O(B*N*D). It is
    batch-vectorized. Only optional MAP decoding loops over sequences.
    """
    counts = _counts(allowed_counts)
    if type(decode) is not bool:
        raise ValueError("decode must be a boolean")
    lengths, valid_gaps = _validate(features, mask, gap_logits, counts)
    batch, width, _ = features.shape
    max_count = counts[-1]
    safe_logits = torch.where(valid_gaps, gap_logits, torch.zeros_like(gap_logits))
    gaps = safe_logits[:, 1:]
    real_gaps = lengths - 1
    prefix = _prefix_subsets(gaps, max_count - 1)
    if width > 1:
        relative = torch.arange(width - 1, device=features.device)[None, :]
        reverse_ids = (real_gaps[:, None] - 1 - relative).clamp_min(0)
        reversed_gaps = gaps.gather(1, reverse_ids)
        reversed_gaps = torch.where(relative < real_gaps[:, None], reversed_gaps,
                                    torch.zeros_like(reversed_gaps))
    else:
        reversed_gaps = gaps
    suffix = _prefix_subsets(reversed_gaps, max_count - 1)

    combinations = [gaps.new_zeros(batch)]
    log_weights = [gaps.new_full((batch,), -torch.inf)]
    for count in range(1, max_count + 1):
        selected = count - 1
        # With at most three selected gaps, a short sum is more accurate than
        # subtracting nearly equal log-gamma values for long sequences.
        correction = torch.zeros_like(lengths, dtype=torch.float64)
        for item in range(1, selected + 1):
            correction = correction + (lengths - item).clamp_min(1).double().log() - math.log(item)
        # Choosing every gap has exactly one configuration. Preserve its exact
        # zero so roundoff cannot disturb a tie with the one-segment path.
        correction = torch.where(lengths == count, torch.zeros_like(correction), correction)
        correction = correction.to(gaps.dtype)
        combinations.append(correction)
        if count in counts:
            weight = prefix[selected].gather(1, real_gaps[:, None]).squeeze(1) - correction
            weight = weight.masked_fill(lengths < count, -torch.inf)
        else:
            weight = gaps.new_full((batch,), -torch.inf)
        log_weights.append(weight)
    log_combinations = torch.stack(combinations, 1)
    log_weights = torch.stack(log_weights, 1)
    log_partition = _logsumexp(log_weights, 1)
    if not bool(torch.isfinite(log_partition).all()):
        raise ValueError("segmentation partition exceeds the supported numerical range")
    count_probs = (log_weights - log_partition[:, None]).exp()

    first_probs = gaps.new_zeros(gaps.shape)
    last_probs = gaps.new_zeros(gaps.shape)
    boundary_probs = gaps.new_zeros(gaps.shape)
    positions = torch.arange(1, width, device=features.device)[None, :]
    after = (lengths[:, None] - positions - 1).clamp_min(0)
    suffix_after = [table.gather(1, after) for table in suffix]
    for count in counts:
        selected = count - 1
        if selected == 0:
            continue
        offset = gaps - log_combinations[:, count, None] - log_partition[:, None]
        valid = valid_gaps[:, 1:] & (lengths[:, None] >= count)
        first_log = offset + suffix_after[selected - 1]
        last_log = offset + prefix[selected - 1][:, :-1]
        first_probs = first_probs + first_log.masked_fill(~valid, -torch.inf).exp()
        last_probs = last_probs + last_log.masked_fill(~valid, -torch.inf).exp()
        sides = torch.stack([prefix[left][:, :-1] + suffix_after[selected - 1 - left]
                             for left in range(selected)], 1)
        gap_log = offset + _logsumexp(sides, 1)
        boundary_probs = boundary_probs + gap_log.masked_fill(~valid, -torch.inf).exp()

    safe_features = torch.where(mask[..., None], features, torch.zeros_like(features))
    cumulative = safe_features.cumsum(1)
    total = cumulative[:, -1]
    whole_mean = total / lengths[:, None]
    first_means = cumulative[:, :-1] / positions.clamp_min(1)[..., None]
    last_means = (total[:, None] - cumulative[:, :-1]) / (lengths[:, None] - positions).clamp_min(1)[..., None]
    first = whole_mean * count_probs[:, 1, None] + (first_probs[..., None] * first_means).sum(1)
    last = whole_mean * count_probs[:, 1, None] + (last_probs[..., None] * last_means).sum(1)
    pooled = torch.cat((first, last), 1)
    if not bool(torch.isfinite(pooled).all()):
        raise ValueError("pooled features exceed the supported numerical range")
    full_boundary_probs = torch.cat((gaps.new_zeros((batch, 1)), boundary_probs), 1)

    map_boundaries = None
    map_counts = None
    if decode:
        decoded = []
        detached_logits = safe_logits.detach()
        for row, length in enumerate(lengths.tolist()):
            ordering = torch.argsort(detached_logits[row, 1:length], descending=True, stable=True) + 1
            best_score = -math.inf
            best = ()
            for count in counts:
                if count > length:
                    continue
                chosen = ordering[:count - 1]
                # Integer combinations give identical corrections for genuine
                # combinatorial ties, independent of tensor summation roundoff.
                score = detached_logits[row, chosen].sum().item() - math.log(math.comb(length - 1, count - 1))
                if score > best_score:
                    best_score = score
                    best = tuple(sorted(chosen.tolist()))
            decoded.append(best)
        map_boundaries = tuple(decoded)
        map_counts = torch.tensor([len(row) + 1 for row in decoded], device=features.device)
    return SegmentationResult(pooled, count_probs, full_boundary_probs, log_partition,
                              map_boundaries, map_counts, safe_logits, valid_gaps,
                              log_combinations, counts)


def segmentation_nll(result: SegmentationResult, target_boundaries: Tensor,
                     reduction: str = "mean") -> Tensor:
    """Negative log probability of complete teacher boundary sets.

    target_boundaries is a bool [B,N] tensor using the same before-item offsets.
    This supervises the whole partition, including its count. No training label
    or external compound analyzer is built into this package.
    """
    if not isinstance(result, SegmentationResult):
        raise TypeError("result must be a SegmentationResult")
    if not isinstance(target_boundaries, Tensor) or target_boundaries.dtype != torch.bool:
        raise ValueError("target boundaries must be a boolean tensor")
    if target_boundaries.shape != result._valid_gaps.shape or target_boundaries.device != result._valid_gaps.device:
        raise ValueError("target boundaries must match the result shape and device")
    if bool((target_boundaries & ~result._valid_gaps).any()):
        raise ValueError("target boundaries must be valid internal gaps")
    counts = target_boundaries.sum(1) + 1
    admitted = torch.zeros_like(counts, dtype=torch.bool)
    for count in result._allowed_counts:
        admitted = admitted | (counts == count)
    if not bool(admitted.all()):
        raise ValueError("teacher partition has a disallowed segment count")
    if reduction not in ("mean", "sum", "none"):
        raise ValueError("reduction must be mean, sum, or none")
    score = torch.where(target_boundaries, result._gap_logits,
                        torch.zeros_like(result._gap_logits)).sum(1)
    correction = result._log_combinations.gather(1, counts[:, None]).squeeze(1)
    losses = result.log_partition - score + correction
    return losses.mean() if reduction == "mean" else losses.sum() if reduction == "sum" else losses

