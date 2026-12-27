"""EXP008 neural-arm smoke tests on fictional rows only."""
import importlib.util
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "compound_allomorphs"))
sys.path.insert(0, os.path.dirname(__file__))

if importlib.util.find_spec("torch") is not None:
    from exp008_neural import build_vocab, encode_batch, predict, train_model

ROWS = [
    {"surface": "bokhus", "boundaries": (3,)},
    {"surface": "skolhus", "boundaries": (4,)},
    {"surface": "husbok", "boundaries": (3,)},
    {"surface": "bokbok", "boundaries": (3,)},
]


@unittest.skipUnless(importlib.util.find_spec("torch"),
                     "torch not installed")
class NeuralArmTest(unittest.TestCase):
    def test_vocab_reserves_padding_and_unseen(self):
        vocab = build_vocab(ROWS)
        self.assertNotIn(0, vocab.values())
        self.assertNotIn(1, vocab.values())
        self.assertEqual(len(vocab), len(set("".join(r["surface"]
                                                     for r in ROWS))))

    def test_encode_batch_targets_are_before_item_offsets(self):
        vocab = build_vocab(ROWS)
        ids, targets = encode_batch(ROWS[:1], vocab, 6)
        self.assertEqual(ids[0].tolist(),
                         [vocab[c] for c in "bokhus"])
        self.assertEqual(targets[0].tolist(),
                         [False, False, False, True, False, False])

    def test_train_and_predict_smoke(self):
        # Shorten training for the smoke test by monkeypatching epochs.
        import exp008_neural
        exp008_neural.EPOCHS = 2
        try:
            model, vocab, excluded = train_model(ROWS, seed=11)
        finally:
            exp008_neural.EPOCHS = 30
        self.assertEqual(excluded, 0)
        cuts = predict(model, vocab, "bokhus")
        self.assertIsInstance(cuts, tuple)
        self.assertLessEqual(len(cuts), 3)
        self.assertTrue(all(0 < c < 6 for c in cuts))


if __name__ == "__main__":
    unittest.main()
