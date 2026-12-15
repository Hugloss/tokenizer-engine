"""Focused controls for representation, optimization and held-out families."""
from dataclasses import replace
import unittest
import numpy as np
from fixture import make_rows,legacy_rows,mention
from features import Encoder,bank_keys,typed
from model import Siamese,ScalarWide,fit,nll
from benchmark import check_splits,prepare,collision,ARMS,ALL,guard


class ModelTests(unittest.TestCase):
    def test_splits(self):
        rows=make_rows();legacy=legacy_rows()
        check_splits(rows,legacy);self.assertEqual(len(rows),384)
        self.assertEqual(len(legacy),96)
        with self.assertRaises(ValueError):
            check_splits(rows+(replace(rows[0],id="duplicate",split="test"),),legacy)
        with self.assertRaises(ValueError):
            check_splits(rows+(replace(legacy[0],id="old",family="new",split="train"),),legacy)

    def test_train_only(self):
        train=(mention("båten",(("vid","bilen"),("huset",))),)
        enc=Encoder(train)
        unknown=mention("ΩΨ",(("aldrighörd",),()))
        self.assertNotIn("1:ω",enc.vocab["char"])
        self.assertNotIn("l:p1:aldrighörd",enc.vocab["context"])
        self.assertEqual(enc.scalar.root_frequencies,{"båten":1})
        self.assertTrue(all(k in bank_keys(train[0])["char"] for k in enc.vocab["char"]))
        enc.mention(unknown)
        self.assertNotIn("1:ω",enc.vocab["char"])

    def test_literal_and_context(self):
        a=mention("växt3",(("vid","skärmen"),("huset",)),True)
        b=mention("växt3",(("vid","skärmen"),("huset",)))
        enc=Encoder((a,b))
        self.assertEqual(typed(a),(("literal","växt3"),))
        v=enc.mention(a)
        self.assertFalse(v[0].any());self.assertFalse(v[1].any());self.assertTrue(v[2].any())
        self.assertTrue(enc.mention(b)[0].any())

    def test_order_and_symmetry(self):
        a=mention("fil",((),("datorn","inte","verktyget")))
        b=mention("fil",((),("verktyget","inte","datorn")))
        e=Encoder((a,b))
        self.assertNotEqual(bank_keys(a)["context"],bank_keys(b)["context"])
        from fixture import Pair
        p=Pair("x","x","context","train",a,b,0)
        q=replace(p,left=b,right=a)
        x=e.transform((p,));z=e.transform((q,))
        np.testing.assert_array_equal(x[0],z[0])
        net=Siamese(x[0].shape[1],tuple(u.shape[1] for u,v in x[1]),7)
        np.testing.assert_allclose(net.probabilities(x,ALL),net.probabilities(z,ALL),atol=0,rtol=0)

    def test_gradients(self):
        rng=np.random.default_rng(42)
        s=rng.uniform(size=(5,4));banks=tuple((rng.normal(size=(5,3)),rng.normal(size=(5,3))) for _ in range(3))
        x=s,banks;y=np.array([0,1,1,0,1])
        for net,mask in ((Siamese(4,(3,3,3),13,width=3,hidden=5),ALL),
                         (Siamese(4,(3,3,3),13,width=3,hidden=5),(True,False,True)),
                         (ScalarWide(4,5,13),(False,)*3)):
            _,grad=net.loss_grad(x,y,mask)
            for k,p in net.params.items():
                ids=list(np.ndindex(p.shape))
                for idx in (ids[0],ids[len(ids)//2],ids[-1]):
                    val=p[idx];p[idx]=val+1e-6
                    upper=net.loss_grad(x,y,mask)[0]
                    p[idx]=val-1e-6;lower=net.loss_grad(x,y,mask)[0];p[idx]=val
                    self.assertAlmostEqual((upper-lower)/2e-6,grad[k][idx],places=5)

    def test_masks_and_fit(self):
        rng=np.random.default_rng(12)
        x=(rng.uniform(size=(10,4)),tuple((rng.uniform(size=(10,3)),rng.uniform(size=(10,3))) for i in range(3)))
        y=(x[0][:,0]>.4).astype(int);mask=(True,False,True)
        net=Siamese(4,(3,)*3,0)
        b=list(x[1]);b[1]=(b[1][0]+100,b[1][1]+100);changed=(x[0],tuple(b))
        initial=nll(net.probabilities(x,mask),y)
        np.testing.assert_array_equal(net.probabilities(x,mask),net.probabilities(changed,mask))
        a=fit(x,y,x,y,(x,changed),0,mask,"embedding",epochs=40)
        self.assertLess(a.train_loss,initial)
        np.testing.assert_array_equal(a.probabilities[0],a.probabilities[1])
        self.assertLess(a.active_parameters,a.stored_parameters)

    def test_guard(self):
        p=np.array([[.2,.8],[.8,.2]])
        q=guard(p,[{"literal_conflict":True},{"literal_conflict":False}])
        np.testing.assert_array_equal(q,np.array([[1.,0.],[.8,.2]]))
        self.assertEqual(p[0,1],.8)

    def test_inputs(self):
        x,y,m=prepare(make_rows(),legacy_rows())
        self.assertEqual(m["split_sizes"],{"train":192,"dev":72,"test":120,"legacy":96})
        self.assertEqual(len(ARMS),11)
        for s,(scalar,banks) in x.items():
            self.assertEqual(scalar.shape,(len(y[s]),33))
            for a,b in banks:
                self.assertEqual(len(a),len(y[s]))
                for v in (a,b):
                    n=np.linalg.norm(v,axis=1)
                    self.assertTrue((np.isclose(n,0)|np.isclose(n,1)).all())
        for s in ("test","legacy"):
            bound=m["evaluations"][s]["collision_bound"]
            self.assertGreaterEqual(bound["rich_input"]["max_correct"],bound["scalar"]["max_correct"])


if __name__=="__main__":
    unittest.main()
