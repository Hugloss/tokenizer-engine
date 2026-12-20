import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from .compound_features import compound_evidence
from .inputs import InferenceInput

class CountingTokenizer(CompoundTokenizer):
    def __init__(self):
        super().__init__({"skog": 100, "väg": 100})
        self.calls = []
    def analyze(self, word, **kwargs):
        self.calls.append(word)
        return super().analyze(word, **kwargs)

class CompoundEvidenceTests(unittest.TestCase):
    def test_repeated_occurrences(self):
        splitter = CountingTokenizer()
        text = "Ö skogsväg SKOGSVÄG"
        result = compound_evidence(InferenceInput(text), splitter)
        self.assertEqual(len(result), 2)
        self.assertEqual(splitter.calls.count("skogsväg"), 1)
        for item in result:
            self.assertEqual(item.surface, text[item.start:item.end])
            self.assertEqual(item.surface.encode("utf-8"),
                             text.encode("utf-8")[item.byte_start:item.byte_end])
            self.assertIn("väg", item.heads)
            self.assertIn(("skog", "väg"), item.alternatives)

    def test_no_cross_request_cache(self):
        splitter = CountingTokenizer()
        for _ in range(2):
            compound_evidence(InferenceInput("skogsväg"), splitter)
        self.assertEqual(splitter.calls.count("skogsväg"), 2)

    def test_decomposed_unicode(self):
        splitter = CountingTokenizer()
        text = "skogsväg skogsva\u0308g"
        result = compound_evidence(InferenceInput(text), splitter)
        self.assertEqual(len(result), 2)
        self.assertEqual(splitter.calls, ["skogsväg"])
        for item in result:
            self.assertEqual(item.surface, text[item.start:item.end])
            self.assertEqual(item.surface.encode("utf-8"),
                             text.encode("utf-8")[item.byte_start:item.byte_end])
            self.assertIn(("skog", "väg"), item.alternatives)

    def test_optional_inflection_evidence(self):
        from .inflection import ReviewedHeadForms
        forms = ReviewedHeadForms([("vägar", "väg")])
        text = "Ö skogsvägar SKOGSVÄGAR"
        splitter = CountingTokenizer()
        result = compound_evidence(InferenceInput(text), splitter, head_forms=forms)
        self.assertEqual(len(result), 2)
        self.assertEqual(splitter.calls.count("skogsvägar"), 1)
        self.assertEqual(splitter.calls.count("skogsväg"), 1)
        for item in result:
            self.assertEqual(item.alternatives, ())
            self.assertEqual([x.proposed_word for x in item.inflections], ["skogsväg"])
            self.assertEqual(item.surface.encode("utf-8"),
                             text.encode("utf-8")[item.byte_start:item.byte_end])
        self.assertEqual(compound_evidence(InferenceInput(text), CountingTokenizer()), ())
