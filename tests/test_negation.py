"""Authored F2 fixtures. No scope-accuracy claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.negation import find_negations, negation_annotations


class NegationTests(unittest.TestCase):
    def test_contrasts_and_whole_cues(self):
        for contrast in (" utan ", " MEN ", ", UTAN "):
            text = "Inte grönt" + contrast + "blått."
            self.assertEqual(find_negations(text)[0].scope_surface(text), "Inte grönt")
        self.assertEqual(find_negations("ej2 inte_alls éinte"), ())

    def test_scope_to_sentence_end(self):
        text = "Bolaget bedriver inte byggverksamhet."
        (negation,) = find_negations(text)
        self.assertEqual(negation.cue, "inte")
        self.assertEqual(negation.scope_surface(text),
                         "inte byggverksamhet")

    def test_scope_stops_at_contrast_clause(self):
        text = "Vi säljer inte bilar, men vi reparerar dem."
        (negation,) = find_negations(text)
        self.assertEqual(negation.scope_surface(text), "inte bilar")

    def test_no_cue_no_flag(self):
        self.assertEqual(
            find_negations("Bolaget bedriver byggverksamhet utan dröjsmål."),
            ())

    def test_multiple_cues_and_kinds(self):
        text = "Ingen produktion sker här. Det har aldrig funnits någon."
        negations = find_negations(text)
        self.assertEqual([n.cue for n in negations], ["Ingen", "aldrig"])
        annotations = negation_annotations(SourceText(text))
        self.assertEqual([a.kind for a in annotations],
                         ["negation.cue", "negation.scope"] * 2)
        self.assertTrue(all(a.is_registered for a in annotations))

    def test_offsets_exact_with_swedish(self):
        text = "Återförsäljaren erbjuder ej övernattning."
        (negation,) = find_negations(text)
        self.assertEqual(text[negation.cue_start:negation.cue_end], "ej")


if __name__ == "__main__":
    unittest.main()
