import itertools
import math
import unittest

import torch

from tokenizer_engine.neural import segment_pool, segmentation_nll


def exhaustive(features, logits, counts):
    """Independent tiny oracle: explicitly enumerate complete partitions."""
    length = len(features)
    partitions, scores, vectors = [], [], []
    for count in sorted(counts):
        if count > length:
            continue
        for boundaries in itertools.combinations(range(1, length), count - 1):
            partitions.append(boundaries)
            selected = sum((logits[index] for index in boundaries), logits.new_zeros(()))
            scores.append(selected - math.log(math.comb(length - 1, count - 1)))
            first_end = boundaries[0] if boundaries else length
            last_start = boundaries[-1] if boundaries else 0
            vectors.append(torch.cat((features[:first_end].mean(0), features[last_start:].mean(0))))
    scores = torch.stack(scores)
    probabilities = scores.softmax(0)
    pooled = (probabilities[:, None] * torch.stack(vectors)).sum(0)
    count_probs = torch.stack([
        sum((probabilities[index] for index, boundaries in enumerate(partitions)
             if len(boundaries) + 1 == count), probabilities.new_zeros(()))
        for count in range(max(counts) + 1)
    ])
    boundary_probs = torch.stack([
        sum((probabilities[index] for index, boundaries in enumerate(partitions)
             if position in boundaries), probabilities.new_zeros(()))
        for position in range(length)
    ])
    return {"pooled": pooled, "count_probs": count_probs,
            "boundary_probs": boundary_probs, "log_partition": scores.logsumexp(0),
            "partitions": partitions, "scores": scores,
            "map_boundaries": partitions[int(scores.argmax())]}


class ExactSegmentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def assertClose(self, first, second, *, atol=1e-10):
        torch.testing.assert_close(first, second, atol=atol, rtol=atol)

    def test_exact_marginals_pooling_and_map_against_enumeration(self):
        generator = torch.Generator().manual_seed(1907)
        for length in range(1, 8):
            for counts in ((1,), (2,), (1, 3), (2, 4), (1, 2, 3, 4)):
                if min(counts) > length:
                    continue
                with self.subTest(length=length, counts=counts):
                    features = torch.randn((1, length, 3), generator=generator, dtype=torch.float64)
                    logits = torch.randn((1, length), generator=generator, dtype=torch.float64)
                    result = segment_pool(features, torch.ones_like(logits, dtype=torch.bool),
                                          logits, counts, decode=True)
                    expected = exhaustive(features[0], logits[0], counts)
                    for field in ("pooled", "count_probs", "boundary_probs", "log_partition"):
                        self.assertClose(getattr(result, field)[0], expected[field])
                    self.assertEqual(result.map_boundaries, (expected["map_boundaries"],))
                    self.assertEqual(result.map_counts.tolist(), [len(expected["map_boundaries"]) + 1])
                    expected_count = (result.count_probs * torch.arange(max(counts) + 1)).sum(1)
                    self.assertClose(result.boundary_probs.sum(1), expected_count - 1)

    def test_gradients_match_independent_partition_enumeration(self):
        generator = torch.Generator().manual_seed(234)
        for counts in ((2,), (2, 4), (1, 2, 3, 4)):
            features = torch.randn((1, 6, 2), generator=generator, dtype=torch.float64, requires_grad=True)
            logits = torch.randn((1, 6), generator=generator, dtype=torch.float64, requires_grad=True)
            oracle_features = features.detach().clone().requires_grad_()
            oracle_logits = logits.detach().clone().requires_grad_()
            result = segment_pool(features, torch.ones_like(logits, dtype=torch.bool), logits, counts)
            oracle = exhaustive(oracle_features[0], oracle_logits[0], counts)
            loss = (result.pooled.square().sum() + result.count_probs.square().sum()
                    + result.boundary_probs.square().sum() + result.log_partition.sum())
            oracle_loss = (oracle["pooled"].square().sum() + oracle["count_probs"].square().sum()
                           + oracle["boundary_probs"].square().sum() + oracle["log_partition"])
            loss.backward()
            oracle_loss.backward()
            self.assertClose(features.grad, oracle_features.grad)
            self.assertClose(logits.grad, oracle_logits.grad)
            self.assertTrue(torch.isfinite(logits.grad).all())
            self.assertGreater(logits.grad[:, 1:].abs().sum().item(), 0)

    def test_ragged_prefix_padding_invariance_and_gradients(self):
        generator = torch.Generator().manual_seed(58)
        padded = torch.randn((3, 8, 2), generator=generator, dtype=torch.float64)
        logits = torch.randn((3, 8), generator=generator, dtype=torch.float64)
        lengths = (1, 3, 6)
        mask = torch.arange(8)[None, :] < torch.tensor(lengths)[:, None]
        padded[~mask] = float("nan")
        logits[~mask] = float("inf")
        logits[:, 0] = float("nan")
        padded.requires_grad_()
        logits.requires_grad_()
        result = segment_pool(padded, mask, logits, decode=True)
        for row, length in enumerate(lengths):
            short = segment_pool(padded[row:row + 1, :length], mask[row:row + 1, :length],
                                 logits[row:row + 1, :length], decode=True)
            self.assertClose(result.pooled[row], short.pooled[0])
            self.assertClose(result.count_probs[row], short.count_probs[0])
            self.assertClose(result.boundary_probs[row, :length], short.boundary_probs[0])
            self.assertClose(result.log_partition[row], short.log_partition[0])
            self.assertEqual(result.map_boundaries[row], short.map_boundaries[0])
            self.assertEqual(result.boundary_probs[row, length:].sum().item(), 0)
        (result.pooled.square().sum() + result.boundary_probs.sum() + result.log_partition.sum()).backward()
        self.assertTrue(torch.isfinite(padded.grad).all())
        self.assertTrue(torch.isfinite(logits.grad).all())
        self.assertEqual(padded.grad[~mask].abs().sum().item(), 0)
        self.assertEqual(logits.grad[~mask].abs().sum().item(), 0)
        self.assertEqual(logits.grad[:, 0].abs().sum().item(), 0)

    def test_zero_logits_have_uniform_feasible_count_prior(self):
        for length in range(1, 8):
            for counts in ((1, 2, 3, 4), (1, 3), (2, 4)):
                feasible = [count for count in counts if count <= length]
                if not feasible:
                    continue
                features = torch.ones((1, length, 2), dtype=torch.float64)
                result = segment_pool(features, torch.ones((1, length), dtype=torch.bool),
                                      torch.zeros((1, length), dtype=torch.float64), counts, decode=True)
                expected = torch.tensor([1 / len(feasible) if count in feasible else 0
                                         for count in range(max(counts) + 1)], dtype=torch.float64)
                self.assertClose(result.count_probs[0], expected)
                self.assertClose(result.log_partition, torch.tensor([math.log(len(feasible))], dtype=torch.float64))
                self.assertClose(result.pooled, torch.ones((1, 4), dtype=torch.float64))
                if 1 in counts:
                    self.assertEqual(result.map_boundaries, ((),))
                else:
                    oracle = exhaustive(features[0], torch.zeros(length, dtype=torch.float64), counts)
                    self.assertEqual(result.map_boundaries, (oracle["map_boundaries"],))

    def test_singleton_and_teacher_partition_loss(self):
        features = torch.tensor([[[2.0, -3.0]]], dtype=torch.float64, requires_grad=True)
        logits = torch.zeros((1, 1), dtype=torch.float64, requires_grad=True)
        result = segment_pool(features, torch.ones((1, 1), dtype=torch.bool), logits, decode=True)
        self.assertClose(result.pooled, torch.tensor([[2.0, -3.0, 2.0, -3.0]], dtype=torch.float64))
        self.assertEqual(result.map_boundaries, ((),))
        self.assertEqual(result.map_counts.tolist(), [1])
        self.assertEqual(segmentation_nll(result, torch.zeros((1, 1), dtype=torch.bool)).item(), 0)
        result.pooled.sum().backward()
        self.assertClose(features.grad, torch.full_like(features, 2))

    def test_teacher_loss_and_gradients_match_partition_probability(self):
        generator = torch.Generator().manual_seed(712)
        features = torch.randn((2, 6, 2), generator=generator, dtype=torch.float64)
        logits = torch.randn((2, 6), generator=generator, dtype=torch.float64, requires_grad=True)
        oracle_logits = logits.detach().clone().requires_grad_()
        mask = torch.ones((2, 6), dtype=torch.bool)
        teacher = torch.tensor([[False, False, True, False, True, False],
                                [False, True, False, False, False, False]])
        result = segment_pool(features, mask, logits)
        losses = segmentation_nll(result, teacher, "none")
        expected = []
        for row in range(2):
            oracle = exhaustive(features[row], oracle_logits[row], (1, 2, 3, 4))
            boundaries = tuple(teacher[row].nonzero().flatten().tolist())
            index = oracle["partitions"].index(boundaries)
            expected.append(oracle["log_partition"] - oracle["scores"][index])
        expected = torch.stack(expected)
        self.assertClose(losses, expected)
        self.assertClose(segmentation_nll(result, teacher), losses.mean())
        self.assertClose(segmentation_nll(result, teacher, "sum"), losses.sum())
        losses.sum().backward()
        expected.sum().backward()
        self.assertClose(logits.grad, oracle_logits.grad)

    def test_joint_map_is_not_marginal_count_argmax(self):
        # Count 2 has more TOTAL mass, while the sole one-segment partition is
        # individually more probable than each of the five two-segment paths.
        features = torch.ones((1, 6, 1), dtype=torch.float64)
        logits = torch.full((1, 6), 0.5, dtype=torch.float64)
        result = segment_pool(features, torch.ones((1, 6), dtype=torch.bool), logits,
                              allowed_counts=(1, 2), decode=True)
        self.assertEqual(result.count_probs.argmax(1).tolist(), [2])
        self.assertEqual(result.map_counts.tolist(), [1])
        self.assertEqual(result.map_boundaries, ((),))

    def test_extreme_scores_stay_finite_with_finite_gradients(self):
        for dtype in (torch.float32, torch.float64):
            features = torch.arange(14, dtype=dtype).reshape(1, 7, 2).requires_grad_()
            logits = torch.tensor([[0, -1000, 1000, -500, 500, -1000, 1000]],
                                  dtype=dtype, requires_grad=True)
            result = segment_pool(features, torch.ones((1, 7), dtype=torch.bool), logits, decode=True)
            self.assertTrue(torch.isfinite(result.pooled).all())
            self.assertTrue(torch.isfinite(result.count_probs).all())
            self.assertTrue(torch.isfinite(result.boundary_probs).all())
            self.assertTrue(torch.isfinite(result.log_partition).all())
            self.assertAlmostEqual(result.count_probs.sum().item(), 1, places=5)
            (result.pooled.sum() + result.boundary_probs.square().sum() + result.log_partition.sum()).backward()
            self.assertTrue(torch.isfinite(features.grad).all())
            self.assertTrue(torch.isfinite(logits.grad).all())

    def test_invalid_masks_shapes_scores_and_counts_rejected(self):
        features = torch.ones((2, 4, 3), dtype=torch.float64)
        mask = torch.ones((2, 4), dtype=torch.bool)
        logits = torch.zeros((2, 4), dtype=torch.float64)
        bad_masks = (mask.long(), torch.zeros_like(mask),
                     torch.tensor([[True, False, True, False], [True, True, True, True]]))
        for bad in bad_masks:
            with self.assertRaises(ValueError):
                segment_pool(features, bad, logits)
        for counts in ((), (0,), (5,), (True,), (2.0,), (1, 1), "12", 4):
            with self.assertRaises(ValueError):
                segment_pool(features, mask, logits, counts)
        with self.assertRaises(ValueError):
            segment_pool(features[:, :1], mask[:, :1], logits[:, :1], (2,))
        with self.assertRaises(ValueError):
            segment_pool(features[:, :0], mask[:, :0], logits[:, :0])
        with self.assertRaises(ValueError):
            segment_pool(features, mask, logits[:, :3])
        with self.assertRaises(ValueError):
            segment_pool(features.float(), mask, logits)
        with self.assertRaises(ValueError):
            segment_pool(features, mask, logits, decode=1)
        for value in (float("nan"), float("inf"), -float("inf")):
            bad_logits = logits.clone()
            bad_logits[0, 1] = value
            with self.assertRaises(ValueError):
                segment_pool(features, mask, bad_logits)
            bad_features = features.clone()
            bad_features[0, 1, 0] = value
            with self.assertRaises(ValueError):
                segment_pool(bad_features, mask, logits)

    def test_invalid_teacher_partitions_rejected(self):
        features = torch.ones((1, 5, 2), dtype=torch.float64)
        mask = torch.tensor([[True, True, True, False, False]])
        result = segment_pool(features, mask, torch.zeros((1, 5), dtype=torch.float64), (2,))
        for teacher in (torch.zeros((1, 5), dtype=torch.bool),
                        torch.tensor([[True, False, False, False, False]]),
                        torch.tensor([[False, False, False, True, False]]),
                        torch.tensor([[False, True, True, False, False]]),
                        torch.zeros((1, 5)), torch.zeros((1, 4), dtype=torch.bool)):
            with self.assertRaises(ValueError):
                segmentation_nll(result, teacher)
        teacher = torch.tensor([[False, True, False, False, False]])
        with self.assertRaises(ValueError):
            segmentation_nll(result, teacher, "unknown")


if __name__ == "__main__":
    unittest.main()

