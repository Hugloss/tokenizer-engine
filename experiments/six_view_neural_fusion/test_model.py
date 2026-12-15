"""Focused validation of trainable branches and split/evidence boundaries."""
import unittest
from dataclasses import replace
import numpy as np
from benchmark import check_splits, prepare, score, paired, ALL, ARMS
from features import CharacterBPE, SixViewFeatures, Input, VIEWS
from fixture import make_rows, make_lexicon, word, literal
from model import Network, fit, nll


class ModelTests(unittest.TestCase):
    def test_splits(self):
        rows = make_rows()
        check_splits(rows)
        self.assertEqual(len(rows), 600)
        with self.assertRaises(ValueError):
            check_splits(rows + (replace(rows[0], id="new", split="test"),))
        with self.assertRaises(ValueError):
            check_splits(rows + (replace(rows[0], id="new", split="test",
                                          tokens=tuple(reversed(rows[0].tokens))),))

    def test_bpe_reversible(self):
        bpe = CharacterBPE(["växthus"]*5 + ["växthusen"]*3 + ["örnar"]*3)
        for w in ("växthus", "växthuset", "Öhrnar", "W3xthuset"):
            self.assertEqual("".join(bpe.encode(w)), w)

    def test_train_only_and_literal(self):
        train = (Input((word("växthus"), literal("W3-10")), 0),)
        f = SixViewFeatures(train, make_lexicon())
        other = Input((word("drivhus"), literal("w3-10")), 0)
        raw = f.raw(other)
        self.assertIn("id:w3-10", raw["bpe"])
        self.assertNotIn("id:w3-10", f.vocab["bpe"])
        self.assertEqual(f.root_frequencies, {"växthus": 1})
        self.assertTrue(raw["semantic"] & f.vocab["semantic"].keys())
        # No natural-word projections or lowercasing of literal identifier.
        lit = f.raw(Input((literal("växthus"),), 0))
        self.assertEqual(lit["bpe"], {"id:växthus"})
        self.assertTrue(all(not lit[v] for v in VIEWS[1:]))

    def test_context_order_and_focus(self):
        t = Input((word("fil"),word("datorn"),word("verktyget")), 0)
        f = SixViewFeatures((t,), make_lexicon())
        rev = Input((word("fil"),word("verktyget"),word("datorn")), 0)
        a,b = f.raw(t),f.raw(rev)
        self.assertTrue(all(a[v] == b[v] for v in VIEWS[:-1]))
        self.assertNotEqual(a["context"], b["context"])
        self.assertNotIn("r1:w:fil", a["context"])

    def test_gradients(self):
        rng = np.random.default_rng(42)
        x = (rng.normal(size=(5,3)), rng.normal(size=(5,2)))
        y = np.array([0,1,2,1,0])
        for linear in (False, True):
            net = Network((3,2), 3, 5, linear=linear, width=3, fusion=4)
            loss, analytic = net.loss_grad(x,y,(True,True))
            self.assertTrue(np.isfinite(loss))
            count = 0
            for key,p in net.params.items():
                for index in np.ndindex(p.shape):
                    orig = p[index]; step = 1e-6
                    p[index] = orig+step
                    upper = net.loss_grad(x,y,(True,True))[0]
                    p[index] = orig-step
                    lower = net.loss_grad(x,y,(True,True))[0]
                    p[index] = orig
                    self.assertAlmostEqual((upper-lower)/(2*step), analytic[key][index], places=5)
                    count += 1
            self.assertGreater(count, 15)

    def test_mask_and_training(self):
        x = (np.eye(3).repeat(3, axis=0), np.arange(18).reshape(9,2)/18)
        y = np.arange(3).repeat(3)
        mask = (True,False)
        net = Network((3,2), 3, 71)
        np.testing.assert_array_equal(net.probabilities(x,mask),
                                      net.probabilities((x[0],x[1]+100),mask))
        initial = nll(net.probabilities(x,mask),y)
        a = fit(x,y,x,y,x,(3,2),3,71,mask,epochs=80)
        b = fit(x,y,x,y,(x[0],x[1]+100),(3,2),3,71,mask,epochs=80)
        self.assertLess(a.train_loss, initial)
        self.assertEqual(a.best_epoch,b.best_epoch)
        np.testing.assert_array_equal(a.probabilities,b.probabilities)
        np.testing.assert_allclose(a.probabilities.sum(axis=1),1)
        self.assertLess(a.active_parameters,a.stored_parameters)

    def test_arms_and_features(self):
        tasks = prepare(make_rows())
        self.assertEqual(len(ARMS),9)
        self.assertEqual(set(tasks),{"activity","parts","sense"})
        for x,y,dims,meta in tasks.values():
            self.assertEqual(len(dims),len(ALL))
            for s in x:
                for a,d in zip(x[s],dims):
                    self.assertEqual(a.shape,(len(y[s]),d))
                    self.assertTrue(np.all(np.isclose(np.linalg.norm(a,axis=1),0) |
                                           np.isclose(np.linalg.norm(a,axis=1),1)))

    def test_score_and_paired(self):
        y = np.array([0,1])
        new = np.array([[.9,.1],[.2,.8]])
        old = np.array([[.4,.6],[.2,.8]])
        self.assertEqual(score(new,y,[{"phenomenon":"a"},{"phenomenon":"b"}])["correct"],2)
        self.assertEqual(paired(new,old,y),{"corrected":1,"regressed":0,"both_correct":1,"both_wrong":0})


if __name__ == "__main__":
    unittest.main()
