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
