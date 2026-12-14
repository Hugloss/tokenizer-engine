"""EXP049 exact projected shared-vocabulary pair parity and provenance."""

from dataclasses import FrozenInstanceError, replace
from itertools import product
import math
import unittest

from tokenizer_engine.compact_context import (
    compile_compact_context_source, compare_compact_contexts,
)
from tokenizer_engine.compact_source_pair import compile_compact_source_pair
from experiments.projected_source_pair.candidate import (
    BoundCompactMention, ProjectedCompactSourcePair,
    compile_projected_compact_source_pair,
)
from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from experiments.compact_source_pair.benchmark import fixture


def variants(a,b,origleft,origright):
    shared_left=tuple(a.mentions(f"gemensam{i:04d}")[0]
                      for i in range(0,768,6))
    shared_right=tuple(b.mentions(f"gemensam{i:04d}")[0]
                       for i in range(0,768,6))
    no_left=a.mentions("bilade")[::6]
    no_right=b.mentions("bilade")[::6]
    return {
        "unique_loss":(origleft,origright),
        "shared_loss":(shared_left,shared_right),
        "no_loss":(no_left,no_right),
    }


class ProjectedSourcePairExactTests(unittest.TestCase):
    def test_exact_512_vectors_per_frozen_cohort(self):
        a,b,la,lb,_=fixture()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_projected_compact_source_pair(ca,cb)
        legacy=compile_compact_source_pair(ca,cb)
        self.assertIsInstance(pair,ProjectedCompactSourcePair)
        self.assertIsInstance(pair.compiled, type(legacy))
        self.assertEqual(pair.common_vocabulary,legacy.common_vocabulary)
        for name,(left,right) in variants(a,b,la,lb).items():
            with self.subTest(cohort=name):
                self.assertEqual(len(left),128)
                self.assertEqual(len(right),128)
                ac=tuple(ca.prepare(m) for m in left)
                bc=tuple(cb.prepare(m) for m in right)
                ap=tuple(pair.bind(m) for m in ac)
                bp=tuple(pair.bind(m) for m in bc)
                checks=0
                for i in range(256):
                    j,k=i%128,(17*i+11)%128
                    for x,y in ((j,k),(k,j)):
                        got=pair.compare(ap[x],bp[y])
                        self.assertEqual(got,legacy.compare(ac[x],bc[y]))
                        self.assertEqual(got,compare_compact_contexts(ac[x],bc[y]))
                        self.assertEqual(got,compare_prepared_contexts(
                            prepare_mention_context(a,left[x]),
                            prepare_mention_context(b,right[y])))
                        self.assertEqual(got,pair.compare(bp[y],ap[x]))
                        self.assertTrue(all(0 <= z <= 1 and math.isfinite(z)
                                            for z in got.vector))
                        checks+=1
                self.assertEqual(checks,512)

    def test_shared_missing_projection_and_no_loss(self):
        a,b,la,lb,_=fixture()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_projected_compact_source_pair(ca,cb)
        left=ca.prepare(a.mentions("gemensam0000")[0])
        right=cb.prepare(b.mentions("gemensam0000")[0])
        x,y=pair.bind(left),pair.bind(right)
        self.assertIn("gemensam0000",pair.common_vocabulary)
        self.assertEqual(x.missing_shared_types,frozenset({"gemensam0000"}))
        self.assertEqual(y.missing_shared_types,frozenset({"gemensam0000"}))
        self.assertEqual(pair.compare(x,y),compare_compact_contexts(left,right))
        repeated=pair.bind(ca.prepare(a.mentions("bilade")[0]))
        self.assertEqual(repeated.missing_shared_types,frozenset())
        unique=pair.bind(ca.prepare(a.mentions("uniktA0000")[0]))
        self.assertEqual(unique.missing_shared_types,frozenset())
        self.assertNotEqual(unique.evidence.missing_full_types,frozenset())

    def test_exact_cross_source_empty_punctuation_unicode_cases(self):
        cases=(
            ("🐎\x00!","🐎"),
            ("Åsa bilade till Europa.","bilade"),
            ("Åsa bilade upp golvet.","Åsa bilade"),
            ("Det gamla källar-golvet.", "källar-golvet"),
            ("Straße STRASSE straße.","Straße"),
            ("東京 🐎\x00 å\u0308", "å\u0308"),
            ("unikt111 unikt222","unikt111"),
        )
        sources=[]
        for text,term in cases:
            d=ContextDocument.from_text(text)
            m=TextSpan(text.index(term),text.index(term)+len(term),term)
            sources.append((d,m,compile_compact_context_source(d)))
        for (ad,am,ac),(bd,bm,bc) in product(sources,repeat=2):
            pair=compile_projected_compact_source_pair(ac,bc)
            xa,xb=pair.bind(ac.prepare(am)),pair.bind(bc.prepare(bm))
            got=pair.compare(xa,xb)
            expected=compare_prepared_contexts(
                prepare_mention_context(ad,am),
                prepare_mention_context(bd,bm))
            self.assertEqual(got,expected)
            self.assertEqual(got,pair.compare(xb,xa))

    def test_original_pair_or_other_source_is_rejected(self):
        a,b,la,lb,_=fixture()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_projected_compact_source_pair(ca,cb)
        x,y=pair.bind(ca.prepare(la[0])),pair.bind(cb.prepare(lb[0]))
        with self.assertRaises(TypeError):
            pair.bind(la[0])
        with self.assertRaises(TypeError):
            pair.compare(la[0],y)
        with self.assertRaises(ValueError):
            pair.compare(x,x)
        otherca=compile_compact_context_source(a)
        self.assertEqual(otherca.source_sha256,ca.source_sha256)
        with self.assertRaises(ValueError):
            pair.bind(otherca.prepare(la[0]))
        otherpair=compile_projected_compact_source_pair(ca,cb)
        with self.assertRaises(ValueError):
            pair.compare(otherpair.bind(ca.prepare(la[0])),y)

    def test_forged_bound_projection_and_missing_source_rejected(self):
        a,b,la,lb,_=fixture()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_projected_compact_source_pair(ca,cb)
        evidence=ca.prepare(a.mentions("gemensam0000")[0])
        bound=pair.bind(evidence)
        with self.assertRaises(ValueError):
            replace(bound,missing_shared_types=frozenset())
        with self.assertRaises(ValueError):
            replace(bound,evidence=replace(evidence,
                         missing_full_types=frozenset({"unknown_source_type"})))
        with self.assertRaises(TypeError):
            replace(bound,missing_shared_types=())
        with self.assertRaises(TypeError):
            compile_projected_compact_source_pair(a,cb)

    def test_public_read_only_derived_evidence(self):
        a,b,la,lb,_=fixture()
        pair=compile_projected_compact_source_pair(
            compile_compact_context_source(a),compile_compact_context_source(b))
        x=pair.bind(pair.left_source.prepare(la[0]))
        self.assertIs(x.pair,pair)
        self.assertIsInstance(x,BoundCompactMention)
        self.assertIsInstance(pair.common_vocabulary,frozenset)
        self.assertEqual(x.missing_shared_types,
                         x.evidence.missing_full_types & pair.common_vocabulary)
        with self.assertRaises((FrozenInstanceError,AttributeError)):
            x.missing_shared_types=frozenset()
        with self.assertRaises((FrozenInstanceError,AttributeError)):
            pair.compiled=pair.compiled


if __name__=="__main__":
    unittest.main()
