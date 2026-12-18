import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.sense_router import ContextDocument
from mention_evidence import prepare_mention_evidence


class MentionEvidenceTests(unittest.TestCase):
    def test_repeated_homograph(self):
        doc = ContextDocument.from_text("säljer lager och hyr ut lager")
        tokenizer = CompoundTokenizer({"lager":20})
        a,b = [x for x in prepare_mention_evidence(doc, tokenizer)
               if x.context.word == "lager"]
        self.assertIs(a.lexical.snapshot,b.lexical.snapshot)
        self.assertNotEqual(a.context.start,b.context.start)
        self.assertEqual(a.context.left_neighbor,"säljer")
        self.assertEqual(b.context.left_neighbor,"ut")
        self.assertEqual(a.context.document_sha256,doc.sha256)
        self.assertEqual(b.context.document_sha256,doc.sha256)

    def test_empty(self):
        self.assertEqual(prepare_mention_evidence(ContextDocument.from_text(""),
                         CompoundTokenizer({"bil":20})), ())

    def test_selective_preparation(self):
        doc = ContextDocument.from_text("lager och lager")
        tokenizer = CompoundTokenizer({"lager":20})
        all_items = prepare_mention_evidence(doc, tokenizer)
        selected = prepare_mention_evidence(doc, tokenizer, mentions=(doc.words[2],doc.words[0]))
        self.assertEqual(selected, (all_items[2],all_items[0]))
        self.assertIs(selected[0].lexical.snapshot,selected[1].lexical.snapshot)
        self.assertEqual(prepare_mention_evidence(doc, tokenizer, mentions=()), ())
        with self.assertRaises(ValueError):
            prepare_mention_evidence(doc, tokenizer, mentions=(doc.words[0],doc.words[0]))
        foreign = ContextDocument.from_text("bil").words[0]
        with self.assertRaises(ValueError):
            prepare_mention_evidence(doc, tokenizer, mentions=(foreign,))
