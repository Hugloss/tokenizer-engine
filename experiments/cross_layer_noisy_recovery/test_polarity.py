import unittest
from .polarity import scoped_tokens, positive_text

class PolarityTests(unittest.TestCase):
    def excluded(self, text):
        return [t.surface for t in scoped_tokens(text) if t.excluded]

    def test_exclusion(self):
        self.assertEqual(self.excluded("Vi levererar takluckor utan takplåt."),
                         ["takplåt"])
        self.assertEqual(self.excluded("Filter till pump, inte själva pumpen."),
                         ["själva", "pumpen"])

    def test_additive(self):
        for marker in ("även", "också"):
            self.assertEqual(self.excluded(
                f"Vi säljer inte bara cyklar, utan {marker} reservdelar."), [])

    def test_scope_reset(self):
        self.assertEqual(self.excluded("Inte takplåt. Vi säljer takluckor."),
                         ["takplåt"])
        self.assertEqual(self.excluded("Inte takplåt men takluckor."),
                         ["takplåt"])

    def test_idiom(self):
        self.assertEqual(self.excluded("Utan tvekan säljer vi cyklar."), [])

    def test_mask_offsets(self):
        text = "Örnar utan takplåt."
        masked = positive_text(text)
        self.assertEqual(len(masked), len(text))
        self.assertEqual(masked[:5], "Örnar")
        self.assertNotIn("takplåt", masked)

    def test_decomposed_additive_and_exclusion_spans(self):
        from unicodedata import normalize
        for form in ("NFC", "NFD"):
            for marker in ("även", "också"):
                text = normalize(form, f"Säljer inte bara väg, utan {marker} plåt. Utan räls.")
                tokens = scoped_tokens(text)
                self.assertEqual(self.excluded(text), [normalize(form, "räls")])
                self.assertEqual(tokens[0].surface, normalize(form, "Säljer"))
                self.assertEqual(len(positive_text(text)), len(text))
                for token in tokens:
                    self.assertEqual(token.surface, text[token.start:token.end])
