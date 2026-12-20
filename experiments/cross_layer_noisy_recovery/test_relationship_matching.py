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

    def test_policy_disagreement(self):
        source = InferenceInput("Lagar skor.")
        expected = {"override": "repair", "recovery": "sales",
                    "agreement": None, "conflict_guard": None}
        for policy, value in expected.items():
            self.assertEqual(predict_relationship(source, self.labels, self.cues,
                             lambda s, c: "sales", policy=policy), value)

    def test_policy_missing_fallback(self):
        source = InferenceInput("Lagar skor.")
        for policy in ("override", "recovery", "agreement", "conflict_guard"):
            expected = None if policy == "agreement" else "repair"
            self.assertEqual(predict_relationship(source, self.labels, self.cues,
                             lambda s, c: None, policy=policy), expected)

    def test_decomposed_cue_matches_in_both_arms(self):
        for bound in (False, True):
            prediction = predict_relationship(InferenceInput("Sa\u0308ljer skor."),
                                              self.labels, self.cues,
                                              lambda *_: None, bound=bound)
            self.assertEqual(prediction, "sales")
