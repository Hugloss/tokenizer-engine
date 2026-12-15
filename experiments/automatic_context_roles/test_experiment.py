import unittest
from dataclasses import replace
import numpy as np
from fixture import make_rows,render
from extractor import words,rule,candidates,Encoder,probabilities,loss_grad,extract
from benchmark import check_splits,byte_span,vector,restore_metric

class RoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=make_rows()

    def test_splits(self):
        check_splits(self.rows)
        self.assertEqual(len(self.rows),442)
        self.assertEqual(sum(r.split=="test" for r in self.rows),156)

    def test_bytes(self):
        for c in self.rows:
            for span in (c.focus,*(c.gold or ())):
                a,b=byte_span(c.text,span)
                self.assertEqual(c.text.encode()[a:b].decode(),c.text[slice(*span)])

    def test_repeat_boundaries(self):
        for style in ("repeated","novel_repeated","boundary","boundary_repeated"):
            for j in (0,1):
                text,focus,gold=render("båge","skog","hus",style,j)
                scoped=words(text,focus)
                self.assertNotIn("båge",[w.norm for w in scoped])
                if gold:self.assertTrue(set(gold)<={w.span for w in scoped})
                if style.startswith("boundary") or j==0:
                    self.assertGreater(len(words(text,focus,False)),len(scoped))

    def test_rule_direction_and_null(self):
        for style in ("forward","reverse","but","rather","repeated"):
            text,focus,gold=render("båge","skog","hus",style,0)
            self.assertEqual(rule(words(text,focus)),gold)
        for style in ("incomplete","alternative","uncertain","conflict","boundary","boundary_repeated","novel"):
            text,focus,_=render("båge","skog","hus",style,0)
            self.assertIsNone(rule(words(text,focus)))

    def test_source_only(self):
        c=self.rows[0]
        enc=Encoder(self.rows[:13],"structured")
        a=enc.encode([c]);b=enc.encode([replace(c,gold=c.gold[::-1],expected="different",family="unseen")])
        self.assertTrue(np.array_equal(a.x,b.x));self.assertEqual(a.spans,b.spans)
        self.assertNotEqual(a.gold[0],b.gold[0])
        self.assertEqual(len(candidates(c.text,c.focus,"structured")[0]),len(a.x))
        with self.assertRaises(ValueError):words(c.text,(0,1))

    def test_train_vocabulary(self):
        enc=Encoder([r for r in self.rows if r.split=="train"],"structured")
        self.assertLessEqual(len(enc.vocab),384)
        self.assertFalse(any("syftar" in k for k in enc.vocab))
        before=enc.vocab.copy();enc.encode([r for r in self.rows if r.split=="test"])
        self.assertEqual(before,enc.vocab)

    def test_gradient_and_distribution(self):
        data=Encoder(self.rows[:13],"structured",32).encode(self.rows[:4])
        w=np.random.default_rng(42).normal(0,.1,data.x.shape[1])
        _,g=loss_grad(data,w);e=1e-5
        for i in range(len(w)):
            d=np.zeros_like(w);d[i]=e
            num=(loss_grad(data,w+d)[0]-loss_grad(data,w-d)[0])/(2*e)
            self.assertAlmostEqual(num,g[i],places=7)
        p=probabilities(data,w)
        np.testing.assert_allclose(np.add.reduceat(p,data.starts),1.)

    def test_abstention(self):
        c=self.rows[0];data=Encoder(self.rows[:13],"raw").encode([c])
        p=np.full(len(data.x),.5/(len(data.x)-1));p[data.gold[0]]=.5
        self.assertEqual(extract(data,p,.50)[0][0],c.gold)
        self.assertIsNone(extract(data,p,.65)[0][0])

    def test_prior_guard(self):
        _,enc,replay=restore_metric(0)
        self.assertGreater(replay["verified_prior_probabilities"],0)
        c=next(r for r in self.rows if r.phenomenon=="oov")
        self.assertEqual(vector(c,c.gold,enc)[1],"oov")
        self.assertEqual(vector(c,[(0,1),c.gold[1]],enc)[1],"out_of_scope")
        self.assertEqual(vector(c,None,enc)[1],"no_roles")

if __name__=="__main__":unittest.main()
