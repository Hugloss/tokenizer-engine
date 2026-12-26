"""Check agreement of the document producers on authored Unicode text."""
import unittest

from tokenizer_engine.contract import Decision, Hypothesis, SourceText, Span
from tokenizer_engine.contract_io import ContractPayload, dumps, loads
from tokenizer_engine.hierarchy import hierarchy_annotations
from tokenizer_engine.mwe import MweIndex, mwe_annotations
from tokenizer_engine.negation import negation_annotations
from tokenizer_engine.occurrences import occurrence_annotations
from tokenizer_engine.segmentation import candidate_boundaries, segment_annotations
from tokenizer_engine.sentences import find_sentences, sentence_annotations


class AnnotationLayerTests(unittest.TestCase):
    def test_sentence_context_and_negation_survive_layer_round_trip(self):
        source = SourceText("Åsa sa ”Inte i dag!”\r\n\u00a0\r\ni dag är det öppet.")
        sentences = sentence_annotations(source)
        hierarchy = hierarchy_annotations(source)
        mentions = occurrence_annotations(source, "i dag")
        phrases = mwe_annotations(source, MweIndex(["i dag"]))
        negation = negation_annotations(source)
        segments = segment_annotations(source, min_chars=0)

        self.assertEqual([s.terminator for s in find_sentences(source.text)], ["!", "."])
        self.assertEqual([b.kind for b in candidate_boundaries(source.text)], ["paragraph"])
        self.assertEqual([s.span for s in sentences],
                         [a.span for a in hierarchy if a.kind == "sentence"])
        self.assertEqual([a.span for a in mentions], [a.span for a in phrases])
        self.assertEqual(len(mentions), 2)
        self.assertEqual(negation[1].span.surface(source), "Inte i dag")
        self.assertEqual(negation[1].span.end, mentions[0].span.end)
        self.assertEqual(len(segments), 2)
        self.assertEqual("".join(a.span.surface(source) for a in segments), source.text)

        span = Span.of(source, 0, len(source.text))
        layer = Hypothesis(span, hierarchy + mentions + phrases + negation, partition=False)
        payload = ContractPayload(source, (Decision(span, "accepted", layer, layer),))
        restored = loads(dumps(payload))
        self.assertEqual(restored, payload)
        encoded = source.text.encode("utf-8")
        for annotation in restored.decisions[0].safe.annotations:
            s = annotation.span
            self.assertEqual(encoded[s.byte_start:s.byte_end].decode(), s.surface(source))

    def test_different_settings_can_produce_the_same_match(self):
        source = SourceText("Vi går i dag.")
        for left, right in (
            (mwe_annotations(source, MweIndex(["i dag"])),
             mwe_annotations(source, MweIndex(["i dag", "till exempel"]))),
            (segment_annotations(source, min_chars=20),
             segment_annotations(source, min_chars=30)),
            (segment_annotations(source, min_strength=0.6),
             segment_annotations(source, min_strength=0.8)),
            (occurrence_annotations(source, "i dag"),
             occurrence_annotations(source, "I DAG")),
        ):
            with self.subTest(producer=left[0].provenance.producer):
                self.assertEqual(left[0].span, right[0].span)
                self.assertTrue(left[0].provenance.config_fingerprint)
                self.assertNotEqual(left[0].provenance.config_fingerprint,
                                    right[0].provenance.config_fingerprint)

    def test_scope_keeps_internal_quotes_and_trims_clause_whitespace(self):
        for text, expected in (("Inte ”rött”.", "Inte ”rött”"),
                               ("Inte grönt\t, men blått.", "Inte grönt"),
                               ("Inte grönt… Nästa.", "Inte grönt")):
            with self.subTest(text=text):
                source = SourceText(text)
                _, scope = negation_annotations(source)
                self.assertEqual(scope.span.surface(source), expected)


if __name__ == "__main__":
    unittest.main()
