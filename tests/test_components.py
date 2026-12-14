"""Independent numerical controls for component pooling and paired InfoNCE."""
import unittest
import torch
from torch.nn import functional as F
from tokenizer_engine.components import pool_components, paired_component_contrastive


class ComponentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    @staticmethod
    def reference(features, boundaries, length):
        cuts = [0] + [i for i in range(1, length) if boundaries[i]] + [length]
        return torch.stack([features[a:b].mean(0) for a,b in zip(cuts, cuts[1:])])

    def test_all_component_means_match_independent_slices_and_padding(self):
        gen = torch.Generator().manual_seed(500)
        for total in range(1, 9):
            for k in range(1, min(5, total + 1)):
                h = torch.randn((1, total + 3, 5), generator=gen, dtype=torch.float64)
                mask = torch.arange(total + 3)[None, :] < total
                h[~mask] = float('nan')
                b = torch.zeros((1, total + 3), dtype=torch.bool)
                for i in range(1, k):
                    b[0, i] = True
                p = pool_components(h, mask, b, max_components=5)
                oracle = self.reference(h[0], b[0], total)
                torch.testing.assert_close(p.vectors[0, :k], oracle)
                self.assertEqual(p.valid.sum().item(), k)
                self.assertEqual(p.counts.tolist(), [k])
                self.assertEqual(p.lengths.sum().item(), total)
                self.assertEqual(p.vectors[0, k:].abs().sum().item(), 0)

    def test_gradients_and_finite_differences(self):
        h = torch.randn((2, 6, 3), dtype=torch.float64, requires_grad=True)
        mask = torch.tensor([[True,True,True,True,False,False], [True]*6])
        boundaries = torch.tensor([[False,True,False,True,False,False],
                                   [False,False,True,False,True,False]])
        self.assertTrue(torch.autograd.gradcheck(
            lambda x: pool_components(x, mask, boundaries).vectors,
            (h,), eps=1e-6, atol=1e-6, rtol=1e-5))
        result = pool_components(h, mask, boundaries)
        result.vectors.square().sum().backward()
        self.assertEqual(h.grad[~mask].abs().sum().item(),0)
        self.assertTrue(torch.isfinite(h.grad).all())

    def test_admission_failures(self):
        h = torch.ones((1,4,2))
        mask = torch.tensor([[True, True, True, False]])
        boundary = torch.tensor([[False, True, False, False]])
        for x in (0, 65, True, 2.5):
            with self.assertRaises(ValueError):
                pool_components(h,mask,boundary,x)
        for bad in (torch.tensor([[True,False,True,False]]),
                    torch.tensor([[False,False,False,False]])):
            with self.assertRaises(ValueError):
                pool_components(h,bad,boundary)
        for bad in (torch.tensor([[True,False,False,False]]),
                    torch.tensor([[False,True,False,True]]),
                    torch.tensor([[False,True,True,False]])):
            with self.assertRaises(ValueError):
                pool_components(h,mask,bad,2)
        for bad in (h.double().nan_to_num().fill_(float('nan')),):
            with self.assertRaises(ValueError):
                pool_components(bad,mask,boundary)
        with self.assertRaises(ValueError):
            pool_components(h.long(),mask,boundary)

    def test_contrastive_exact_formula_and_finite_gradients(self):
        a = torch.tensor([[1.,0.],[0.,1.],[-1.,0.]], dtype=torch.float64, requires_grad=True)
        b = torch.tensor([[0.8,0.2],[0.2,0.8],[-1.,0.]], dtype=torch.float64, requires_grad=True)
        got = paired_component_contrastive(a,b,0.2)
        logits = F.normalize(a,dim=-1) @ F.normalize(b,dim=-1).T / 0.2
        expected = 0.5 * (F.cross_entropy(logits,torch.arange(3))
                          + F.cross_entropy(logits.T,torch.arange(3)))
        torch.testing.assert_close(got, expected)
        got.backward()
        self.assertTrue(torch.isfinite(a.grad).all())
        self.assertGreater(a.grad.abs().sum().item(),0)

    def test_contrastive_matched_pairs_beats_swapped_and_rejects_bad_inputs(self):
        x = torch.eye(3)
        matched = paired_component_contrastive(x,x)
        mismatched = paired_component_contrastive(x,torch.roll(x,1,0))
        self.assertLess(matched.item(),mismatched.item())
        for a,b,temp in ((x,x,0),(x,x,11),(x,x,float('nan')),
                         (x[:1],x[:1],0.2),(x.long(),x.long(),0.2),
                         (x,x[:2],0.2),(x,torch.ones_like(x).fill_(float('inf')),0.2)):
            with self.assertRaises(ValueError):
                paired_component_contrastive(a,b,temp)


if __name__ == '__main__':
    unittest.main()
