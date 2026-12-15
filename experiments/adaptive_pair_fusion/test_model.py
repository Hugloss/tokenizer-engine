"""Finite-difference, type/split, mask and architecture comparison controls."""
from dataclasses import replace
import unittest
import numpy as np
from features import PairFeatures,conflict,typed
from fixture import make_rows,mention,SYNONYMS,RELATED
from model import InteractionNetwork,Network,fit,nll
from benchmark import check_splits,prepare,guard,ALL,ARMS


class ModelTests(unittest.TestCase):
    def test_splits(self):
        rows=make_rows();check_splits(rows)
        self.assertEqual(len(rows),264)
        with self.assertRaises(ValueError):
            check_splits(rows+(replace(rows[0],id="duplicate",split="test"),))
        # A variant of a train row with novel contexts still leaks family/focus.
        leaked=replace(rows[0],id="leaked",family="new",split="test",
                       right=replace(rows[0].right,right=("novel",)))
        with self.assertRaises(ValueError):
            check_splits(rows+(leaked,))

    def test_user_examples_and_typed_ids(self):
        rows=make_rows()
        test=[r for r in rows if r.split=="test"]
        self.assertTrue(any(typed(r.left)==(("word","växthuset"),) and
                            typed(r.right)==(("word","w3xthuset"),) and r.same for r in test))
        self.assertTrue(any(typed(r.left)==(("word","örnar"),) and
                            typed(r.right)==(("word","öhrnar"),) and r.same for r in test))
        encoder=PairFeatures([mention("kvarn"),mention("qvarn")],SYNONYMS,RELATED)
        a,b=mention("ID-80",literal=True),mention("id-80",literal=True)
        self.assertTrue(conflict(a,b));self.assertTrue(conflict(a,mention("ID-80")))
        x=encoder.compare(a,b)
        self.assertFalse(any(x[0][:4]))
        self.assertTrue(all(not any(v) for v in x[1:5]))
        self.assertEqual(encoder.root_frequencies,{"kvarn":1,"qvarn":1})

    def test_same_sound_not_same_answer(self):
        encoder=PairFeatures([mention("hjul"),mention("jul")],SYNONYMS,RELATED)
        a,b=mention("hjul"),mention("jul")
        self.assertTrue(any(encoder.compare(a,b)[3][:2]))
        r=next(r for r in make_rows() if r.cohort=="sound" and r.right.focus==b.focus)
        self.assertEqual(r.same,0)

    def test_compound_and_context(self):
        e=PairFeatures([mention("kvarn")],SYNONYMS,RELATED)
        self.assertEqual(e.compare(mention("värmeväxlare"),mention("värme växlare"))[1][4:],(1.,1.))
        a=mention("fil",((),("datorn","inte","verktyget")))
        b=mention("fil",((),("verktyget","inte","datorn")))
        v=e.compare(a,b)[5]
        self.assertEqual(v[3],1.)
        self.assertLess(v[2],1.)

    def test_null_gate_is_fixed_and_counts_matched(self):
        rng=np.random.default_rng(10);x=tuple(rng.uniform(size=(4,3)) for _ in range(6))
        g=InteractionNetwork((3,)*6,2,7,interaction="gate")
        c=InteractionNetwork((3,)*6,2,7,interaction="residual")
        base=Network((3,)*6,2,7)
        np.testing.assert_array_equal(g.probabilities(x,ALL),base.probabilities(x,ALL))
        np.testing.assert_array_equal(c.probabilities(x,ALL),base.probabilities(x,ALL))
        self.assertEqual(g.parameter_count(ALL),c.parameter_count(ALL))
        np.testing.assert_allclose(g.weights(x,ALL),np.ones((4,6))/6)

    def test_gradients(self):
        rng=np.random.default_rng(23)
        x=tuple(rng.uniform(.1,.9,size=(5,2)) for _ in range(6));y=np.array([0,1,1,0,1])
        for kind in ("gate","residual"):
            for mask in (ALL,(True,False,True,True,False,True)):
                net=InteractionNetwork((2,)*6,2,19,interaction=kind)
                # Nonzero scores; avoid all-zero symmetry and inactive masks.
                net.params["gateW"][:]=rng.normal(0,.1,net.params["gateW"].shape)
                net.params["gateb"][:]=rng.normal(0,.1,6)
                loss,grad=net.loss_grad(x,y,mask)
                self.assertTrue(np.isfinite(loss))
                for k,p in net.params.items():
                    indices=list(np.ndindex(p.shape))
                    for idx in (indices[0],indices[len(indices)//2],indices[-1]):
                        orig=p[idx];p[idx]=orig+1e-6
                        upper=net.loss_grad(x,y,mask)[0]
                        p[idx]=orig-1e-6;lower=net.loss_grad(x,y,mask)[0];p[idx]=orig
                        self.assertAlmostEqual((upper-lower)/2e-6,grad[k][idx],places=5)

    def test_mask_and_fit(self):
        rng=np.random.default_rng(7);x=tuple(rng.uniform(size=(9,2)) for _ in range(6))
        y=(x[0][:,0]>.4).astype(int);mask=(True,True,False,True,True,True)
        changed=list(x);changed[2]=np.full_like(x[2],100)
        net=InteractionNetwork((2,)*6,2,0,interaction="gate")
        np.testing.assert_array_equal(net.probabilities(x,mask),net.probabilities(tuple(changed),mask))
        w=net.weights(x,mask)
        self.assertTrue((w[:,2]==0).all());np.testing.assert_allclose(w.sum(axis=1),1)
        a=fit(x,y,x,y,x,0,mask,"gate",epochs=40)
        b=fit(x,y,x,y,tuple(changed),0,mask,"gate",epochs=40)
        self.assertLess(a.train_loss,nll(net.probabilities(x,mask),y))
        np.testing.assert_array_equal(a.probabilities,b.probabilities)
        np.testing.assert_array_equal(a.weights,b.weights)
        self.assertLess(a.active_parameters,a.stored_parameters)

    def test_guard_does_not_accept(self):
        p=np.array([[.2,.8],[.8,.2],[.4,.6]])
        q=guard(p,[{"literal_conflict":True},{"literal_conflict":False},{"literal_conflict":False}])
        np.testing.assert_array_equal(q,np.array([[1.,0.],[.8,.2],[.4,.6]]))
        self.assertEqual(p[0,1],.8)

    def test_prepared_shapes(self):
        groups,x,y,meta=prepare(make_rows())
        self.assertEqual(meta["split_sizes"],{"train":120,"dev":48,"test":96})
        self.assertEqual(len(ARMS),11)
        for s in x:
            for a in x[s]:
                self.assertEqual(len(a),len(y[s]))
                self.assertTrue(((0<=a)&(a<=1)).all())

if __name__=="__main__":
    unittest.main()
