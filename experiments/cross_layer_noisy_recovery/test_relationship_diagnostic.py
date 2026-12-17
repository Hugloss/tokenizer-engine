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
