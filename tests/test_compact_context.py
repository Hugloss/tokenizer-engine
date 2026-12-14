"""EXP042 compact document evidence: independent parity and source isolation."""
from dataclasses import FrozenInstanceError, replace
from itertools import product
import math
import unittest

from tokenizer_engine.compact_context import (
    CompactMentionEvidence, CompiledCompactContextSource,
    compile_compact_context_from_index, compile_compact_context_source,
    compare_compact_contexts,
)
from tokenizer_engine.context_document_index import compile_mention_source
from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.context_sets import (
    compile_context_sets, compare_compiled_contexts,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


def doc_at(text, term):
    doc=ContextDocument.from_text(text)
    start=text.index(term)
    mention=TextSpan(start,start+len(term),term)
    return doc, mention


def check_pair(left, lm, right, rm, left_comp=None, right_comp=None):
    original_a=prepare_mention_context(left,lm)
    original_b=prepare_mention_context(right,rm)
    old=compare_prepared_contexts(original_a,original_b)
    left_comp = left_comp or compile_compact_context_source(left)
    right_comp = right_comp or compile_compact_context_source(right)
    a=left_comp.prepare(lm)
    b=right_comp.prepare(rm)
    current=compare_compact_contexts(a,b)
    assert a.materialize_prepared() == original_a
    assert b.materialize_prepared() == original_b
    assert a.full_token_set == frozenset(original_a.full_tokens)
    assert b.full_token_set == frozenset(original_b.full_tokens)
    assert current == old
    assert current.vector == compare_compiled_contexts(
        compile_context_sets(original_a),
        compile_context_sets(original_b),
    ).vector
    assert all(0 <= n <= 1 and math.isfinite(n) for n in current.vector)
    return (a,b,current)


class CompactContextExactContracts(unittest.TestCase):
    def test_exact_512_nontrivial_same_source_vectors(self):
        # A controlled mixture of 64 repeated-focus and 64 unique-focus
        # mentions: removing one unique word must change full Jaccard.
        text=" ".join(
            f"Åsa bilade unik{i:04d} snöväg." for i in range(768)
        )
        source=ContextDocument.from_text(text)
        common=source.mentions("bilade")[::12]
        unique=tuple(source.mentions(f"unik{i:04d}")[0]
                     for i in range(0,768,12))
        mentions=tuple(x for pair in zip(common,unique) for x in pair)
        self.assertEqual(len(mentions),128)
        idx=compile_mention_source(source)
        compact=compile_compact_context_from_index(idx)
        originals=tuple(idx.prepare(m) for m in mentions)
        derived=tuple(compact.prepare(m) for m in mentions)
        compiled=tuple(compile_context_sets(x) for x in originals)
        checks=0
        nonunit=0
        for i in range(256):
            j,k=i%128,(17*i+11)%128
            for x,y in ((j,k),(k,j)):
                actual=compare_compact_contexts(derived[x],derived[y])
                self.assertEqual(actual,compare_prepared_contexts(
                    originals[x],originals[y]))
                self.assertEqual(actual,compare_compiled_contexts(
                    compiled[x],compiled[y]))
                if actual.whole_jaccard < 1:
                    nonunit+=1
                checks+=1
        self.assertEqual(checks,512)
        self.assertGreater(nonunit,0)

    def test_cross_document_and_independently_compiled_same_doc(self):
        samples=(
            ("Åsa bilade till Europa.","bilade"),
            ("Åsa bilade upp källargolvet.","bilade"),
            ("Åsa bilade.", "Åsa"),
            ("Åsa bilade.", "bilade"),
            ("unik111 unik222 bilade.", "unik111"),
            ("unik111 unik222 bilade.", "unik222"),
            ("unika unikb unikc.", "unika"),
            ("unika unikb unikc.", "unikb"),
            ("🐎\x00Straße bilade!","Straße"),
            ("🐎\x00Straße bilade!","bilade"),
            ("bilade","bilade"),
            ("🐎\x00!","🐎"),
        )
        src=tuple(doc_at(*x) for x in samples)
        for i in range(len(src)):
            for j in range(len(src)):
                ld,lm=src[i]
                rd,rm=src[j]
                a,b,result=check_pair(ld,lm,rd,rm)
                self.assertEqual(result,compare_compact_contexts(b,a))
                self.assertEqual(a.document_sha256,ld.sha256)

        ld,lm=src[4]
        first=compile_compact_context_source(ld)
        second=compile_compact_context_source(ld)
        self.assertIsNot(first,second)
        self.assertEqual(compare_compact_contexts(
            first.prepare(lm),second.prepare(lm)
        ),compare_prepared_contexts(
            prepare_mention_context(ld,lm),
            prepare_mention_context(ld,lm)
        ))

    def test_all_overlapped_types_missing_and_empty_vocabulary(self):
        d,m=doc_at("å å å.", "å å")
        prepared=prepare_mention_context(d,m)
        current=compile_compact_context_source(d).prepare(m)
        self.assertEqual(current.full_token_set,frozenset({"å"}))
        self.assertEqual(current.missing_full_types,frozenset())
        self.assertEqual(current.materialize_prepared(),prepared)
        entire=TextSpan(0,len(d.text),d.text)
        current=compile_compact_context_source(d).prepare(entire)
        self.assertEqual(current.full_token_set,frozenset())
        self.assertEqual(current.missing_full_types,frozenset({"å"}))
        self.assertEqual(current.materialize_prepared().full_tokens,())
        empty=ContextDocument.from_text("🐎\x00! ...")
        e=compile_compact_context_source(empty).prepare(TextSpan(0,1,"🐎"))
        self.assertEqual(e.source.vocabulary,frozenset())
        self.assertEqual(compare_compact_contexts(e,e).whole_jaccard,0.0)

    def test_inside_word_multiword_and_punctuation_annotations(self):
        text="Åsa källar-golvet bilade upp golvet. 🐎\x00Straße"
        doc=ContextDocument.from_text(text)
        source=compile_compact_context_source(doc)
        for term in (
            "Åsa","källar","golvet","källar-golvet","lar-g",
            "bilade upp","🐎\x00Straße","Straße",text,
        ):
            start=text.index(term)
            m=TextSpan(start,start+len(term),term)
            current=source.prepare(m)
            self.assertEqual(current.materialize_prepared(),
                             prepare_mention_context(doc,m))
            self.assertEqual(current.full_token_set,
                             frozenset(prepare_mention_context(doc,m).full_tokens))

    def test_unique_focus_removed_only_if_all_occurrences_overlap(self):
        text="unikt0001 Åsa unikt0001 unikt0002 bilade."
        d=ContextDocument.from_text(text)
        c=compile_compact_context_source(d)
        m1=d.mentions("unikt0001")[0]
        m2=d.mentions("unikt0002")[0]
        a=c.prepare(m1)
        b=c.prepare(m2)
        self.assertNotIn("unikt0001",a.missing_full_types)
        self.assertIn("unikt0002",b.missing_full_types)
        self.assertIn("unikt0001",a.full_token_set)
        self.assertNotIn("unikt0002",b.full_token_set)
        self.assertEqual(compare_compact_contexts(a,b),
                         compare_prepared_contexts(
                             prepare_mention_context(d,m1),
                             prepare_mention_context(d,m2)))

    def test_existing_index_reuse_does_not_walk_source_again(self):
        doc=ContextDocument.from_text(
            "Åsa bilade till Europa. Hon bilade upp golvet. 🐎\x00"
        )
        traversals=[]
        class SingleWalk(tuple):
            def __iter__(self):
                traversals.append("source")
                if len(traversals)>1:
                    raise AssertionError("document.words traversed again")
                return super().__iter__()
        guarded=replace(doc,words=SingleWalk(doc.words))
        c=compile_compact_context_source(guarded)
        self.assertEqual(traversals,["source"])
        self.assertEqual(dict(c.token_counts),dict(
            __import__("collections").Counter(
                word.surface.casefold() for word in doc.words
            )))
        for _ in range(100):
            for m in doc.mentions("bilade"):
                a=c.prepare(m)
                self.assertEqual(a.materialize_prepared(),
                                 prepare_mention_context(doc,m))
                self.assertEqual(compare_compact_contexts(a,a).vector,
                                 compare_prepared_contexts(
                                     prepare_mention_context(doc,m),
                                     prepare_mention_context(doc,m)).vector)
        self.assertEqual(traversals,["source"])

    def test_immutable_public_source_and_full_tuple_absent(self):
        d,m=doc_at("Åsa bilade upp golvet.", "bilade")
        c=compile_compact_context_source(d)
        a=c.prepare(m)
        self.assertIsInstance(c,CompiledCompactContextSource)
        self.assertIsInstance(a,CompactMentionEvidence)
        self.assertIs(c.document,d)
        self.assertEqual(c.source_sha256,d.sha256)
        self.assertEqual(c.word_count,len(d.words))
        self.assertEqual(c.vocabulary,frozenset(c.token_counts))
        self.assertNotIn("full_tokens", CompactMentionEvidence.__dataclass_fields__)
        self.assertNotIn("full_tokens",a.__slots__)
        self.assertEqual(len(a.window_tokens),len(a.left_tokens)+len(a.right_tokens))
        with self.assertRaises((FrozenInstanceError,AttributeError)):
            a.word="changed"
        with self.assertRaises(TypeError):
            c.token_counts["åsa"]=100
        self.assertEqual(c,compile_compact_context_from_index(c.index))

    def test_invalid_span_and_type_rejected(self):
        d,m=doc_at("Jag bilade till Europa.","bilade")
        c=compile_compact_context_source(d)
        for x in (TextSpan(-1,1,"J"),TextSpan(4,4,""),
                  TextSpan(4,9,"false"),TextSpan(True,8,"bilade"),
                  TextSpan(1,100,""),"bilade",None):
            with self.subTest(x=x),self.assertRaises(ValueError):
                c.prepare(x)
        with self.assertRaises(TypeError):
            compile_compact_context_source(None)
        with self.assertRaises(TypeError):
            compile_compact_context_from_index(d)
        with self.assertRaises(TypeError):
            compare_compact_contexts(m,m)


if __name__=="__main__":
    unittest.main()
