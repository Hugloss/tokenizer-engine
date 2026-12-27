"""Checks for migrated legacy pooling and task-neutral residual features."""
import math
import unittest
import torch
from torch.nn import functional as F
from tokenizer_engine.legacy_pooling import candidate_means, pool, segment_weights
from tokenizer_engine.neural import segment_pool
from tokenizer_engine.encoder import (CausalResidualSequenceEncoder,
                                      ResidualSequenceEncoder)


class ExtractedAlgorithmsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_fixed_split_and_dynamic_boundary_routing(self):
        mask = torch.tensor([[True, True, True, True, False], [True, True, True, False, False]])
        logits = torch.tensor([[100., 0., 1., 3., 100.], [100., 3., 0., 100., 100.]],
                              requires_grad=True)
        fixed, _, fixed_split = segment_weights(logits, mask, "fixed")
        hard, _, split = segment_weights(logits, mask, "dynamic")
        self.assertEqual(fixed_split.tolist(), [2, 1])
        self.assertEqual(split.tolist(), [3, 1])
        self.assertTrue(torch.equal(fixed.sum(1), mask.float()))
        self.assertTrue(torch.equal(hard.sum(1), mask.float()))
        hard[:, 0].sum().backward()
        self.assertTrue(torch.isfinite(logits.grad).all())
        self.assertGreater(logits.grad[:, 1:4].abs().sum().item(), 0)

    def test_exact_soft_legacy_matches_variable_engine_with_fixed_count_two(self):
        torch.manual_seed(19)
        mask = torch.tensor([[True] * 5 + [False] * 2, [True] * 7])
        # The frozen legacy routine assumes the character encoder has zeroed
        # padded features. The new general engine masks them itself.
        features = torch.randn((2, 7, 3), dtype=torch.float64)
        features = features.masked_fill(~mask[..., None], 0).detach().requires_grad_(True)
        scores = torch.randn((2, 7), dtype=torch.float64, requires_grad=True)
        old, _, _ = pool(features, mask, scores, "soft", False)
        new = segment_pool(features, mask, scores, allowed_counts=(2,))
        torch.testing.assert_close(old, new.pooled, atol=1e-10, rtol=1e-10)
        old_grad = torch.autograd.grad(old.square().sum(), (features, scores), retain_graph=True)
        new_grad = torch.autograd.grad(new.pooled.square().sum(), (features, scores))
        # Legacy pooling leaks gradient to zero-valued padded feature slots:
        # compare only admitted positions and retain that limitation explicitly.
        torch.testing.assert_close(old_grad[0][mask], new_grad[0][mask], atol=1e-10, rtol=1e-10)
        torch.testing.assert_close(old_grad[1], new_grad[1], atol=1e-10, rtol=1e-10)

    def test_fixed_global_fusion_agrees_with_published_arithmetic(self):
        h = torch.tensor([[[1., 2.], [2., 3.], [3., 4.], [5., 8.], [9., 9.]]], dtype=torch.float64)
        mask = torch.tensor([[True, True, True, True, False]])
        scores = torch.tensor([[0., .1, 1., -.2, 100.]], dtype=torch.float64)
        plain, _, _ = pool(h, mask, scores, "soft", False)
        fused, _, _ = pool(h, mask, scores, "soft", True)
        expected = (plain + torch.cat((h[:, :4].mean(1), h[:, :4].max(1).values), 1)) / math.sqrt(2)
        torch.testing.assert_close(fused, expected)
        candidate, valid = candidate_means(h,mask)
        self.assertEqual(candidate.shape, (1,5,4))
        self.assertEqual(valid.tolist(), [[False,True,True,True,False]])

    def test_residual_backbone_matches_direct_original_operations(self):
        torch.manual_seed(11)
        encoder = ResidualSequenceEncoder(257)
        ids = torch.tensor([[2, 5, 6, 0, 0], [1, 255, 256, 7, 0]])
        features, mask = encoder(ids)
        h = encoder.embedding(ids).transpose(1,2)
        for conv in encoder.blocks:
            h = (h + F.gelu(conv(h))) * mask[:,None,:]
        torch.testing.assert_close(features, h.transpose(1,2))
        self.assertEqual(features[0, 3:].abs().sum().item(), 0)
        self.assertEqual(features.shape, (2,5,32))
        torch.testing.assert_close(encoder(ids)[0], features)
        torch.testing.assert_close(encoder(F.pad(ids,(0,3)))[0][:,:5], features)

    def test_causal_encoder_future_mask_invariance(self):
        torch.manual_seed(11)
        encoder = CausalResidualSequenceEncoder(257)
        base = torch.tensor([[2, 5, 6, 0, 0], [1, 255, 256, 7, 3]])
        features, mask = encoder(base)
        self.assertEqual(features.shape, (2, 5, 32))
        self.assertEqual(features[0, 3:].abs().sum().item(), 0.0)
        # Changing any future (valid) token must not change earlier
        # positions; padding positions stay padding.
        for cut in range(1, 5):
            altered = base.clone()
            replacement = torch.tensor([[11, 12, 13, 14, 15],
                                        [21, 22, 23, 24, 25]])
            altered[:, cut:] = torch.where(base[:, cut:] != 0,
                                           replacement[:, cut:],
                                           base[:, cut:])
            torch.testing.assert_close(encoder(altered)[0][:, :cut],
                                       features[:, :cut])
        # The noncausal encoder must fail the same property.
        noncausal = ResidualSequenceEncoder(257)
        altered = base.clone()
        altered[:, 1:] = 99
        self.assertFalse(torch.allclose(noncausal(altered)[0][:, :1],
                                        noncausal(base)[0][:, :1]))

    def test_causal_encoder_invalid_admission(self):
        for dims in ((1, 32, 3, 0), (257, 0, 3, 0), (257, 32, 0, 0)):
            with self.assertRaises(ValueError):
                CausalResidualSequenceEncoder(*dims)
        enc = CausalResidualSequenceEncoder(257)
        with self.assertRaises(ValueError):
            enc(torch.tensor([[1, 0, 2]]))

    def test_invalid_encoder_admission(self):
        for dims in ((1,32,3,0),(257,0,3,0),(257,32,0,0),(257,32,3,257)):
            with self.assertRaises(ValueError):
                ResidualSequenceEncoder(*dims)
        enc = ResidualSequenceEncoder(257)
        for invalid in (torch.tensor([[0,0]]),torch.tensor([[1,0,2]]),
                        torch.tensor([1,2]),torch.tensor([[1.,2.]])):
            with self.assertRaises(ValueError):
                enc(invalid)


if __name__ == "__main__":
    unittest.main()
