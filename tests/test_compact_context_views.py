"""EXP039: exact nine-feature compatibility without repeated full token copies."""

from dataclasses import FrozenInstanceError, replace
import random
import unittest

from tokenizer_engine.compact_context_views import (
    CompactMentionEvidence, compare_compact_contexts,
    compile_compact_context_source,
)
from tokenizer_engine.context_document_index import (
    compile_mention_source,
)
from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


def span(text, target, occurrence=0):
    begin=0
    for _ in range(occurrence+1):
        begin=text.index(target,begin)
        end=begin+len(target)
        begin_next=end
        if _ < occurrence:
            begin=begin_next
    return TextSpan(begin,end,text[begin:end])


def expected(document_a,mention_a,document_b,mention_b):
    return compare_prepared_contexts(
        prepare_mention_context(document_a,mention_a),
        prepare_mention_context(document_b,mention_b),
    )


class CompactContextTests(unittest.TestCase):
    def test_exact_parity_many_annotated_positions_same_source(self):
        text=" ".join(
            f"Åsa bilade {i:03d} mot Europa. Sedan bilade upp golvet! "
            f"skogsvägen räddning 🐎{i}."
            for i in range(18)
        )
        doc=ContextDocument.from_text(text)
        idx=compile_mention_source(doc)
        compact=compile_compact_context_source(idx)
        mentions=tuple(doc.words[i] for i in range(0,len(doc.words),3))
        self.assertTrue(len(mentions)>20)
        views=tuple(compact.prepare(m) for m in mentions)
        for i in range(min(32,len(views))):
            a=views[i]
            b=views[(i*7+1)%len(views)]
            self.assertEqual(a.materialize(),idx.prepare(mentions[i]))
            self.assertEqual(a.document_sha256,doc.sha256)
            self.assertEqual(a.byte_start,len(text[:a.start].encode("utf-8")))
            self.assertEqual(a.byte_end,len(text[:a.end].encode("utf-8")))
            self.assertEqual(compare_compact_contexts(a,b),
                             expected(doc,mentions[i],doc,mentions[(i*7+1)%len(views)]))
            self.assertEqual(compare_compact_contexts(a,b),
                             compare_compact_contexts(b,a))
            self.assertEqual(len(compare_compact_contexts(a,b).vector),9)
            self.assertEqual(a.full_vocabulary_size,
                             len(set(a.materialize().full_tokens)))

    def test_global_vocabulary_subtraction_for_unique_and_repeated_terms(self):
        doc=ContextDocument.from_text("alpha bravo alpha gamma")
        idx=compile_mention_source(doc)
        views=compile_compact_context_source(idx)
        a=views.prepare(span(doc.text,"bravo"))
        b=views.prepare(span(doc.text,"gamma"))
        self.assertEqual(a.removed_whole_terms,frozenset({"bravo"}))
        self.assertEqual(b.removed_whole_terms,frozenset({"gamma"}))
        self.assertEqual(compare_compact_contexts(a,b).whole_jaccard,1/3)
        repeated=views.prepare(span(doc.text,"alpha"))
        self.assertEqual(repeated.removed_whole_terms,frozenset())
        self.assertEqual(repeated.full_vocabulary_size,3)
        self.assertEqual(repeated.materialize(),
                         prepare_mention_context(doc,span(doc.text,"alpha")))

    def test_two_separate_sources_exact_cross_document_parity(self):
        a=ContextDocument.from_text("alpha beta gamma alpha 🍀 test. ")
        b=ContextDocument.from_text("gamma delta beta ääni alpha ß. ")
        ca=compile_compact_context_source(compile_mention_source(a))
        cb=compile_compact_context_source(compile_mention_source(b))
        ma=(span(a.text,"beta"),span(a.text,"gamma"),span(a.text,"alpha",1))
        mb=(span(b.text,"beta"),span(b.text,"delta"),span(b.text,"ß"))
        for left in ma:
            for right in mb:
                p=compare_compact_contexts(ca.prepare(left),cb.prepare(right))
                self.assertEqual(p,expected(a,left,b,right))
                self.assertEqual(p,compare_compact_contexts(cb.prepare(right),
                                                          ca.prepare(left)))

    def test_focus_partial_multiword_and_punctuation_overlap(self):
        texts=(
            "bilade ner till europa; sedan bilade upp källargolvet",
            "x foobar y", "ett-två, tre fy r x", "å\\x00🐎 bilade ner",
            "Straße är svår; Straße bilade", "e\\u0301 är inte é.",
            "!!!? @@@@@ @@@@@", "word", "a"
        )
        for text in texts:
            doc=ContextDocument.from_text(text)
            source=compile_compact_context_source(compile_mention_source(doc))
            if not text:
                continue
            annotations=[
                TextSpan(0,len(text),text),
                TextSpan(0,1,text[:1]),
                TextSpan(max(0,len(text)//3),
                         min(len(text),max(0,len(text)//3)+1),
                         text[max(0,len(text)//3):
                              min(len(text),max(0,len(text)//3)+1)]),
            ]
            if len(text)>5:
                annotations.append(TextSpan(1,len(text)-1,text[1:-1]))
            for m in annotations:
                got=source.prepare(m)
                self.assertEqual(got.materialize(),prepare_mention_context(doc,m))
                self.assertEqual(compare_compact_contexts(got,got),
                                 expected(doc,m,doc,m))

    def test_no_second_document_word_source_traversal(self):
        doc=ContextDocument.from_text("Åsa bilade ner. Åsa bilade upp 🐎.")
        compiled=compile_mention_source(doc)
        class Poison:
            def __iter__(self):
                raise AssertionError("document.words traversed again")
        object.__setattr__(doc,"words",Poison())
        source=compile_compact_context_source(compiled)
        mentions=(span(doc.text,"bilade",0),span(doc.text,"bilade",1))
        first=source.prepare(mentions[0])
        last=source.prepare(mentions[1])
        self.assertEqual(first.materialize().document_sha256,doc.sha256)
        self.assertEqual(len(compare_compact_contexts(first,last).vector),9)
        self.assertEqual(source.word_count,len(compiled.folded_words))

    def test_invalid_unicode_and_stale_annotations_fail_closed(self):
        with self.assertRaises(ValueError):
            ContextDocument.from_text("abc\\ud800")
        doc=ContextDocument.from_text("A 🐎 B bilade")
        source=compile_compact_context_source(compile_mention_source(doc))
        with self.assertRaises(TypeError):
            compile_compact_context_source(doc)
        bad=(TextSpan(0,2,"A "),TextSpan(1,1,""),
             TextSpan(1,len(doc.text)+1,"bad"),
             TextSpan(0,1,"wrong"),TextSpan(True,2,"A "),
             TextSpan(0,True,"A"),None,42)
        for item in bad:
            with self.assertRaises(ValueError):
                source.prepare(item)
        with self.assertRaises(TypeError):
            compare_compact_contexts(source.prepare(span(doc.text,"bilade")),
                                     prepare_mention_context(doc,span(doc.text,"bilade")))

    def test_immutable_public_evidence_and_no_full_tokens_attribute(self):
        doc=ContextDocument.from_text("ett ord ett annat ord")
        source=compile_compact_context_source(compile_mention_source(doc))
        view=source.prepare(span(doc.text,"annat"))
        self.assertIsInstance(view,CompactMentionEvidence)
        self.assertFalse(hasattr(view,"full_tokens"))
        with self.assertRaises(FrozenInstanceError):
            view.left_tokens=()
        with self.assertRaises(FrozenInstanceError):
            source.unique_terms=frozenset()
        self.assertEqual(source.unique_terms,frozenset({"ett","ord","annat"}))
        self.assertEqual(view.full_vocabulary_size,2)

    def test_random_small_cross_source_jaccard_parity(self):
        rng=random.Random(31039)
        terms=("åska","väg","x","y","ß","🐎","alpha","beta","q")
        for _ in range(40):
            a=ContextDocument.from_text(" ".join(rng.choices(terms,k=rng.randrange(1,9))))
            b=ContextDocument.from_text(" ".join(rng.choices(terms,k=rng.randrange(1,9))))
            ia=compile_compact_context_source(compile_mention_source(a))
            ib=compile_compact_context_source(compile_mention_source(b))
            for am in a.words[:2]:
                for bm in b.words[:2]:
                    self.assertEqual(
                        compare_compact_contexts(ia.prepare(am),ib.prepare(bm)),
                        expected(a,am,b,bm)
                    )


if __name__=="__main__":
    unittest.main()
