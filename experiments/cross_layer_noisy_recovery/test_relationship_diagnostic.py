import unittest
from .relationship_diagnostic import relationships

class RelationshipTests(unittest.TestCase):
    def test_contrast(self):
        text = "Vi lagar skor men säljer inga nya skor."
        result = relationships(text, {"lagar":"repair","säljer":"sell"}, {"skor":"shoe"})
        self.assertEqual([(r.activity,r.object) for r in result], [("repair","shoe")])
        self.assertEqual(text[slice(*result[0].object_span)], "skor")

    def test_no_cross_activity(self):
        result = relationships("Lagar och säljer skor", {"lagar":"repair","säljer":"sell"}, {"skor":"shoe"})
        self.assertEqual([r.activity for r in result], ["sell"])

    def test_no_cross_sentence(self):
        self.assertEqual(relationships("Lagar. Skor.", {"lagar":"repair"}, {"skor":"shoe"}), ())

    def test_canonical_cues_with_original_offsets(self):
        from unicodedata import normalize
        for form in ("NFC", "NFD"):
            text = normalize(form, "Ö. Säljer vägar!")
            pair, = relationships(text, {"säljer": "sell"}, {"vägar": "road"})
            self.assertEqual((pair.activity, pair.object, pair.clause), ("sell", "road", 1))
            self.assertEqual(text[slice(*pair.activity_span)], normalize(form, "Säljer"))
            self.assertEqual(text[slice(*pair.object_span)], normalize(form, "vägar"))
