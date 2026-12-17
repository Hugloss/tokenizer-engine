import unittest
from .inputs import InferenceInput
from .relationship_matching import predict_relationship

class RelationshipMatchingTests(unittest.TestCase):
    def setUp(self):
        self.labels = {"repair": "lagning", "sales": "handel"}
        self.cues = {"activities": {"lagar": "repair", "säljer": "sell"},
                     "objects": {"skor": "shoe"},
                     "candidate_pairs": {"repair": [["repair", "shoe"]],
                                         "sales": [["sell", "shoe"]]}}

    def test_bound_contrast(self):
        source = InferenceInput("Vi lagar skor men säljer inga nya skor.")
        fallback = lambda s, c: "sales"
        self.assertEqual(predict_relationship(source, self.labels, self.cues, fallback), "repair")
        self.assertIsNone(predict_relationship(source, self.labels, self.cues, fallback, bound=False))

    def test_fallback(self):
        self.assertEqual(predict_relationship(InferenceInput("Okänt"), self.labels,
                         self.cues, lambda s, c: "sales"), "sales")

    def test_conflicting_relationships(self):
        self.assertIsNone(predict_relationship(InferenceInput("Lagar skor. Säljer skor."),
                          self.labels, self.cues, lambda s, c: "sales"))
