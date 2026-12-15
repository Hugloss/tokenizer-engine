import unittest
from dataclasses import replace
import numpy as np
from experiment import ARMS,Metric,Encoder,mention,make_rows,check_splits,prepare,fit,log_loss


class MetricTests(unittest.TestCase):
    def test_splits(self):
        rows=make_rows();check_splits(rows);self.assertEqual(len(rows),408)
        with self.assertRaises(ValueError):
            check_splits(rows+(replace(rows[0],id="duplicate",split="test"),))

    def test_role_invariants(self):
        a=mention("arm","skärmen","betong",0)
        b=mention("arm","skärmen","betong",1)
        c=mention("arm","betong","skärmen",0)
        enc=Encoder((a,b,c))
        np.testing.assert_array_equal(enc.vector(a,"bag"),enc.vector(c,"bag"))
        np.testing.assert_array_equal(enc.vector(a,"role"),enc.vector(b,"role"))
        np.testing.assert_array_equal(enc.vector(a,"signed_role"),-enc.vector(c,"signed_role"))
        self.assertFalse(np.array_equal(enc.vector(a,"order"),enc.vector(b,"order")))
        for arm in ARMS:
            np.testing.assert_array_equal(enc.vector(a,arm),enc.vector(replace(a,focus="different"),arm))
            with self.assertRaises(ValueError):
                enc.vector(replace(a,supported=0),arm)

    def test_train_only(self):
        e=Encoder((mention("arm","skärmen","betong",0),))
        self.assertNotIn("webbservern",e.vocab)
        for arm in ARMS:
            self.assertFalse(e.vector(mention("rot","webbservern","murningen",0),arm).any())

    def test_gradients_and_symmetry(self):
        rng=np.random.default_rng(42);x=(rng.normal(size=(5,4)),rng.normal(size=(5,4)))
        y=np.array([0,1,1,0,1]);net=Metric(4,17,width=3)
        _,g=net.loss_grad(x,y)
        np.testing.assert_array_equal(net.probability(x),net.probability(tuple(reversed(x))))
        for p,grad in zip((net.w,net.b),g):
            for idx in np.ndindex(p.shape):
                val=p[idx];p[idx]=val+1e-6;u=net.loss_grad(x,y)[0]
                p[idx]=val-1e-6;l=net.loss_grad(x,y)[0];p[idx]=val
                self.assertAlmostEqual((u-l)/2e-6,grad[idx],places=5)

    def test_learn_simple_metric(self):
        a=np.eye(2).repeat(4,axis=0);b=a.copy()
        b[::2]*=-1;y=np.tile([0,1],4)
        x=a,b
        p,m=fit(x,y,x,y,x,0,epochs=80)
        self.assertLess(m["training_log_loss"],log_loss(Metric(2,0).probability(x),y))
        np.testing.assert_array_equal(p>.5,y)

    def test_prepared_shapes(self):
        x,y,m=prepare(make_rows())
        self.assertEqual(m["split_sizes"],{"train":192,"dev":72,"test":144})
        for a,data in x.items():
            for s,(u,v) in data.items():
                self.assertEqual(u.shape,v.shape);self.assertEqual(len(u),len(y[s]))
                for f in (u,v):
                    n=np.linalg.norm(f,axis=1);self.assertTrue((np.isclose(n,0)|np.isclose(n,1)).all())
        self.assertTrue(all("webbservern" not in m["vocabulary"] for _ in ARMS))

if __name__=="__main__":
    unittest.main()
