"""EXP045 exact paired-source algebra, provenance and invalid-source tests."""
from dataclasses import FrozenInstanceError, replace
from itertools import product
from unittest.mock import patch
import math
import unittest

from tokenizer_engine.compact_context import (
    CompactMentionEvidence, compile_compact_context_source,
    compare_compact_contexts,
)
from tokenizer_engine.compact_source_pair import (
    CompiledCompactSourcePair, compile_compact_source_pair,
)
from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


def sources():
    texta=" ".join(
        f"Åsa bilade uniktA{i:04d} gemensam{i:04d} väg."
        for i in range(768)
    )
    textb=" ".join(
        f"🐎 bilade uniktB{i:04d} gemensam{i:04d} skog."
        for i in range(768)
    )
    a=ContextDocument.from_text(texta)
    b=ContextDocument.from_text(textb)
    left=tuple(m for two in zip(
        a.mentions("bilade")[::12],
        (a.mentions(f"uniktA{i:04d}")[0] for i in range(0,768,12))
    ) for m in two)
    right=tuple(m for two in zip(
        b.mentions("bilade")[::12],
        (b.mentions(f"uniktB{i:04d}")[0] for i in range(0,768,12))
    ) for m in two)
    return a,b,left,right


class ExactCompactPairContracts(unittest.TestCase):
    def test_exact_512_full_vectors_with_nontrivial_vocab_losses(self):
        a,b,left,right=sources()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_compact_source_pair(ca,cb)
        self.assertGreater(pair.common_type_count,768)
        ac=tuple(ca.prepare(m) for m in left)
        bc=tuple(cb.prepare(m) for m in right)
        original_a=tuple(prepare_mention_context(a,m) for m in left)
        original_b=tuple(prepare_mention_context(b,m) for m in right)
        checks=0
        nonunit=0
        for i in range(256):
            j,k=i%128,(17*i+11)%128
            for x,y in ((j,k),(k,j)):
                frompair=pair.compare(ac[x],bc[y])
                self.assertEqual(frompair,compare_compact_contexts(ac[x],bc[y]))
                self.assertEqual(frompair,compare_prepared_contexts(
                    original_a[x],original_b[y]))
                self.assertEqual(pair.compare(bc[y],ac[x]),frompair)
                self.assertTrue(all(0 <= z <= 1 and math.isfinite(z)
                                    for z in frompair.vector))
                if frompair.whole_jaccard < 1:
                    nonunit+=1
                checks+=1
        self.assertEqual(checks,512)
        self.assertGreater(nonunit,0)

    def test_public_intersection_immutability_and_original_provenance(self):
        a,b,_,_=sources()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_compact_source_pair(ca,cb)
        self.assertIsInstance(pair,CompiledCompactSourcePair)
        self.assertIs(pair.left_source,ca)
        self.assertIs(pair.right_source,cb)
        self.assertEqual(pair.common_vocabulary,ca.vocabulary & cb.vocabulary)
        self.assertEqual(pair.common_type_count,len(pair.common_vocabulary))
        self.assertIn("gemensam0000",pair.common_vocabulary)
        with self.assertRaises((FrozenInstanceError,AttributeError)):
            pair.common_vocabulary=frozenset()
        with self.assertRaises(AttributeError):
            pair.common_vocabulary.add("changed")

    def test_reversed_sources_and_separately_compiled_equal_text(self):
        a,b,left,right=sources()
        ca=compile_compact_context_source(a)
        cb=compile_compact_context_source(b)
        cab=compile_compact_source_pair(ca,cb)
        cba=compile_compact_source_pair(cb,ca)
        x,y=ca.prepare(left[1]),cb.prepare(right[1])
        direct=compare_compact_contexts(x,y)
        self.assertEqual(cab.compare(x,y),direct)
        self.assertEqual(cab.compare(y,x),direct)
        self.assertEqual(cba.compare(x,y),direct)
        self.assertEqual(cba.compare(y,x),direct)
        # Exact text fingerprint equality cannot substitute for source object identity.
        othera=compile_compact_context_source(a)
        self.assertEqual(othera.source_sha256,ca.source_sha256)
        self.assertIsNot(othera,ca)
        with self.assertRaises(ValueError):
            cab.compare(othera.prepare(left[1]),y)
        # Another explicitly compiled source pair is independently valid.
        self.assertEqual(
            compile_compact_source_pair(othera,cb).compare(
                othera.prepare(left[1]),y),direct
        )

    def test_small_empty_and_partial_morphology_controls(self):
        cases=(
            ("🐎\x00!","🐎"),
            ("Åsa bilade upp golvet.", "bilade"),
            ("Det gamla källar-golvet.", "källar-golvet"),
            ("Åsa bilade upp golvet.", "Åsa bilade"),
            ("Straße STRASSE straße.", "Straße"),
            ("東京 🐎\x00 å\u0308", "å\u0308"),
            ("unik111 unik222", "unik111"),
        )
        sources2=[]
        for text,term in cases:
            d=ContextDocument.from_text(text)
            m=TextSpan(text.index(term),text.index(term)+len(term),term)
            sources2.append((d,m,compile_compact_context_source(d)))
        for (ad,am,ac),(bd,bm,bc) in product(sources2,repeat=2):
            pair=compile_compact_source_pair(ac,bc)
            actual=pair.compare(ac.prepare(am),bc.prepare(bm))
            expected=compare_prepared_contexts(
                prepare_mention_context(ad,am),
                prepare_mention_context(bd,bm))
            self.assertEqual(actual,expected)
            self.assertEqual(actual,compare_compact_contexts(
                ac.prepare(am),bc.prepare(bm)))

    def test_one_compiled_source_for_both_sides(self):
        d=ContextDocument.from_text("å å å unikt0001.")
        ca=compile_compact_context_source(d)
        pair=compile_compact_source_pair(ca,ca)
        a,b=(ca.prepare(x) for x in (
            d.mentions("å")[0],d.mentions("unikt0001")[0]))
        self.assertEqual(pair.common_vocabulary,ca.vocabulary)
        self.assertEqual(pair.compare(a,b),compare_compact_contexts(a,b))
        self.assertNotIn("å",a.missing_full_types)
        self.assertIn("unikt0001",b.missing_full_types)

    def test_forged_and_foreign_missing_types_rejected(self):
        a,b,left,right=sources()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_compact_source_pair(ca,cb)
        x,y=ca.prepare(left[1]),cb.prepare(right[1])
        forged=replace(x,missing_full_types=frozenset({"notinoriginal"}))
        with self.assertRaises(ValueError):
            pair.compare(forged,y)
        with self.assertRaises(TypeError):
            compile_compact_source_pair(a,cb)
        with self.assertRaises(TypeError):
            pair.compare(a,y)
        with self.assertRaises(ValueError):
            pair.compare(x,x)

    def test_does_not_materialize_exp042_full_tokens_or_access_source_words(self):
        a,b,left,right=sources()
        ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
        pair=compile_compact_source_pair(ca,cb)
        x,y=ca.prepare(left[0]),cb.prepare(right[0])
        expected=compare_compact_contexts(x,y)
        with patch.object(CompactMentionEvidence,"materialize_prepared",
                          side_effect=AssertionError("full token copy")):
            for _ in range(50):
                self.assertEqual(pair.compare(x,y),expected)


if __name__=="__main__":
    unittest.main()
