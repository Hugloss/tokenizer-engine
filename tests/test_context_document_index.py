"""EXP037 exact source-coordinate, Unicode and single-walk contracts."""

from dataclasses import FrozenInstanceError, replace
from itertools import product
import unittest

from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.context_document_index import (
    CompiledMentionSource, compile_mention_source,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


class MentionSourceIndexContracts(unittest.TestCase):
    def test_exact_many_original_mentions_and_public_evidence(self):
        text = " ".join(
            f"{left} bilade {right}." for left, right in product(
                ("Åsa", "🐎", "snö", "träd", "ß", "bok"),
                ("Europa", "upp", "golv", "källare")
            )
        )
        doc = ContextDocument.from_text(text)
        mentions = doc.mentions("bilade")
        self.assertEqual(len(mentions), 24)
        index = compile_mention_source(doc)
        self.assertIs(index.document, doc)
        self.assertEqual(index.source_sha256, doc.sha256)
        self.assertEqual(index.word_count, len(doc.words))
        self.assertEqual(index.word_starts, tuple(x.start for x in doc.words))
        self.assertEqual(index.word_ends, tuple(x.end for x in doc.words))
        self.assertEqual(index.folded_words,
                         tuple(x.surface.casefold() for x in doc.words))
        for mention in mentions:
            self.assertEqual(index.prepare(mention),
                             prepare_mention_context(doc, mention))
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            index.folded_words = ()
        self.assertEqual(index, compile_mention_source(doc))

    def test_one_original_word_traversal_and_zero_rescans(self):
        doc = ContextDocument.from_text(
            "Åsa bilade till Europa. Hon bilade upp golvet. 🐎\x00"
        )
        calls = []
        class SingleWalk(tuple):
            def __iter__(self):
                calls.append("word-source-read")
                if len(calls) > 1:
                    raise AssertionError("document.words traversed twice")
                return super().__iter__()
        guarded = replace(doc, words=SingleWalk(doc.words))
        index = compile_mention_source(guarded)
        self.assertEqual(calls, ["word-source-read"])
        for _ in range(100):
            for mention in doc.mentions("bilade"):
                self.assertEqual(index.prepare(mention),
                                 prepare_mention_context(doc, mention))
        self.assertEqual(calls, ["word-source-read"])

    def test_unusual_inside_word_multiword_and_punctuation_spans(self):
        text = "Åsa källar-golvet bilade upp golvet. 🐎\x00Straße"
        doc = ContextDocument.from_text(text)
        index = compile_mention_source(doc)
        for surface in (
            "Åsa", "källar", "golvet", "källar-golvet",
            "lar-g", "bilade upp", "🐎\x00Straße", "Straße",
            "Åsa källar-golvet bilade upp golvet. 🐎\x00Straße",
        ):
            start = text.index(surface)
            m = TextSpan(start, start+len(surface), surface)
            self.assertEqual(index.prepare(m), prepare_mention_context(doc, m))

    def test_leading_trailing_punctuation_and_empty_side(self):
        for text, surface in (
            ("bilade", "bilade"),
            ("\x00🐎 bilade!", "bilade"),
            ("bilade 🐎\x00", "bilade"),
            ("Åsa bilade till Europa.", "Åsa"),
            ("Åsa bilade till Europa.", "Europa"),
            ("Straße STRASSE straße.", "Straße"),
        ):
            doc=ContextDocument.from_text(text)
            ix=compile_mention_source(doc)
            start=text.index(surface)
            m=TextSpan(start,start+len(surface),surface)
            self.assertEqual(ix.prepare(m),prepare_mention_context(doc,m))

    def test_no_word_document_and_invalid_mentions(self):
        doc=ContextDocument.from_text("🐎\x00! ..")
        ix=compile_mention_source(doc)
        self.assertEqual(ix.word_count,0)
        mention=TextSpan(0,1,"🐎")
        self.assertEqual(ix.prepare(mention), prepare_mention_context(doc,mention))
        for m in (
            TextSpan(-1,1,"🐎"),
            TextSpan(0,1,"not matched"),
            TextSpan(True,1,"🐎"),
            TextSpan(0,0,""),
            TextSpan(1,999,""),
        ):
            with self.subTest(m=m),self.assertRaises(ValueError):
                ix.prepare(m)
        with self.assertRaises(TypeError):
            compile_mention_source(None)

    def test_compiler_rejects_unsorted_or_forged_source_words(self):
        doc=ContextDocument.from_text("Åsa bilade till Europa.")
        for words in (
            tuple(reversed(doc.words)),
            (TextSpan(0,3,"wrong"),),
            (TextSpan(0,0,""),),
            (TextSpan(-1,2,"Å"),),
        ):
            with self.subTest(words=words),self.assertRaises(ValueError):
                compile_mention_source(replace(doc,words=words))

    def test_reused_features_preserve_exact_pair_comparisons(self):
        doc=ContextDocument.from_text(
            "Åsa bilade till Europa. Åsa bilade upp källargolvet."
        )
        ix=compile_mention_source(doc)
        mentions=doc.mentions("bilade")
        for a,b in product(mentions,repeat=2):
            new_a,new_b=ix.prepare(a),ix.prepare(b)
            old_a,old_b=prepare_mention_context(doc,a),prepare_mention_context(doc,b)
            self.assertEqual(compare_prepared_contexts(new_a,new_b),
                             compare_prepared_contexts(old_a,old_b))
            self.assertEqual(new_a.document_sha256,doc.sha256)


if __name__=="__main__":
    unittest.main()
