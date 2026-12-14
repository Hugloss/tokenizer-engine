"""EXP005 task-consumer controls, independent of held-out fitted results."""
import unittest
import torch
from benchmark import ARMS, Model, encode, pair_indices
from fixture import make_splits


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_training_pair_positives_have_distinct_ids_and_multiple_contexts(self):
        train = make_splits('cued')['train'][:150]
        a, b = pair_indices(train)
        self.assertGreaterEqual(len(a), 2)
        left = [train[i].modifier for i in a]
        self.assertEqual(len(left), len(set(left)))
        for i, j in zip(a, b):
            self.assertNotEqual(i, j)
            self.assertEqual(train[i].modifier, train[j].modifier)
            self.assertNotEqual(train[i].source_id, train[j].source_id)

    def test_byte_boundaries_and_same_parameters(self):
        rows = [r for r in make_splits('cued')['train'] if 'å' in r.text][:4]
        self.assertEqual(len(rows), 4)
        x, labels, boundaries = encode(rows)
        for i, row in enumerate(rows):
            self.assertEqual(bytes((x[i][x[i] != 0] - 1).tolist()).decode('utf-8'), row.text)
            expected = [len(row.text[:k].encode('utf-8')) for k in row.boundaries]
            self.assertEqual(boundaries[i].nonzero().flatten().tolist(), expected)
        params = set()
        for arm in ARMS:
            torch.manual_seed(11)
            model = Model(arm)
            params.add(sum(p.numel() for p in model.parameters()))
            scores, pools = model(x, boundaries)
            self.assertEqual(tuple(scores.shape), (4, 12))
            self.assertEqual(pools.counts.tolist(), [len(r.components) for r in rows])
            self.assertTrue(torch.isfinite(scores).all())
        self.assertEqual(len(params), 1)


if __name__ == '__main__':
    unittest.main()
