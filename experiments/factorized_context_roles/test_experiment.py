import unittest
from dataclasses import replace
import numpy as np
from cases import make_rows,validate
from model import FactorEncoder,candidate_features,reject
from extractor import Encoder,words,loss_grad,probabilities
from runner import reconstruct_arms

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=make_rows()
    def test_splits_and_spans(self):
        validate(self.rows)
    def test_cross_layout(self):
        group=[c for c in self.rows if c.family=="krage" and c.wording=="1" and c.expected=="same"]
        self.assertEqual(len(group),3)
        feature_sets=[candidate_features(c.text,c.focus)[1] for c in group]
        self.assertEqual(feature_sets[0],feature_sets[1]);self.assertEqual(feature_sets[0],feature_sets[2])
        self.assertGreater(len(words(group[1].text,group[1].focus,False)),len(words(group[1].text,group[1].focus)))
    def test_source_features(self):
        c=self.rows[0];enc=FactorEncoder(self.rows[:33])
        a=enc.encode([c]);b=enc.encode([replace(c,gold=c.gold[::-1],expected="different",family="unseen")])
        np.testing.assert_array_equal(a.x,b.x);self.assertNotEqual(a.gold[0],b.gold[0])
        self.assertFalse(any("skärmen" in k for k in enc.vocab))
    def test_all_candidates_equal(self):
        for c in self.rows:
            seq=candidate_features(c.text,c.focus)[0]
            self.assertIn(c.gold,seq)
            self.assertEqual(len(seq),1+len(words(c.text,c.focus))*(len(words(c.text,c.focus))-1))
    def test_gradient(self):
        data=FactorEncoder(self.rows[:33],cap=32).encode(self.rows[:5])
        w=np.random.default_rng(42).normal(0,.1,data.x.shape[1])
        _,g=loss_grad(data,w);e=1e-5
        for j in range(len(w)):
            d=np.zeros_like(w);d[j]=e
            self.assertAlmostEqual((loss_grad(data,w+d)[0]-loss_grad(data,w-d)[0])/(2*e),g[j],places=7)
        np.testing.assert_allclose(np.add.reduceat(probabilities(data,w),data.starts),1.)
    def test_guard(self):
        c=self.rows[0];self.assertIsNone(reject(c.text,c.focus,c.gold))
        for kind,why in (("identical","duplicate"),("alternative","uncertain"),("no_contrast","no_contrast")):
            r=next(c for c in self.rows if c.phenomenon==kind)
            content=[w.span for w in words(r.text,r.focus) if w.norm not in ("gäller","inte","eller","och")]
            self.assertEqual(reject(r.text,r.focus,tuple(content)),why)
        self.assertEqual(reject(c.text,c.focus,((0,1),c.gold[1])),"scope")
    def test_train_vocab(self):
        enc=FactorEncoder([c for c in self.rows if c.split=="train"])
        before=dict(enc.vocab)
        enc.encode([c for c in self.rows if c.split=="test"])
        self.assertEqual(before,enc.vocab);self.assertLessEqual(len(before),384)

if __name__=="__main__":unittest.main()
