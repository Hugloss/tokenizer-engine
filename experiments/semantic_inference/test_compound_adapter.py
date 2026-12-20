import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.sense_router import ContextDocument
from compound_adapter import prepare_document_compounds


class AdapterTests(unittest.TestCase):
    def test_offsets_and_reuse(self):
        text = "å skogsväg skogsväg"
        doc = ContextDocument.from_text(text)
        tokenizer = CompoundTokenizer({"skog":20,"väg":20})
        first, second = [x for x in prepare_document_compounds(doc, tokenizer)
                         if x.snapshot.word == "skogsväg"]
        self.assertIs(first.snapshot, second.snapshot)
        self.assertNotEqual(first.start, second.start)
        for item in (first,second):
            self.assertEqual(text[item.start:item.end], item.snapshot.word)
            self.assertEqual(text.encode()[item.byte_start:item.byte_end].decode(), item.snapshot.word)

    def test_abstention(self):
        tokenizer = CompoundTokenizer({"skog":20,"väg":20,"skogsväg":20})
        item, = prepare_document_compounds(ContextDocument.from_text("skogsväg"), tokenizer)
        self.assertTrue(item.snapshot.decision.abstained)
        self.assertFalse(item.snapshot.decision.safe.is_compound)
        self.assertTrue(any(a.is_compound for a in item.snapshot.analyses))

    def test_empty(self):
        self.assertEqual(prepare_document_compounds(ContextDocument.from_text(""),
                         CompoundTokenizer({"bil":20})), ())
