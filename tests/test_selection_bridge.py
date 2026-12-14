"""WSD002 bridge: learned selection never skips the WSD001 safety guard."""

import unittest
from tokenizer_engine.learned_gate import FamilyModel, GatePolicy
from tokenizer_engine.selection_bridge import route_learned
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate, render_approved,
)

SENSES = (SenseCandidate("travel", "körde bil"),
          SenseCandidate("demolition", "mejslade"))
MODEL = FamilyModel(("travel", "demolition"), ("syntax", "lexicon"),
                    (4.0, 3.0), (0.0, 0.0), "test-only-manual-weights", 0)
POLICY = GatePolicy(0.7)


def evidence(sense):
    return (EvidenceSignal(sense, "pos", "syntax", 2.2),
            EvidenceSignal(sense, "dictionary", "lexicon", 1.8))


class BridgeTests(unittest.TestCase):
    def test_select_individual_occurrences_then_explicitly_render(self):
        doc = ContextDocument.from_text("Jag bilade upp golvet och bilade ner till Europa.")
        first, second = doc.mentions("bilade")
        left = route_learned(doc, first, SENSES, evidence("demolition"), MODEL, POLICY)
        right = route_learned(doc, second, SENSES, evidence("travel"), MODEL, POLICY)
        self.assertEqual((left.learned.choice, right.learned.choice), ("demolition", "travel"))
        self.assertEqual(left.heuristic.decision.reason, "selected")
        self.assertEqual(left.training_sha256, MODEL.training_sha256)
        self.assertEqual(right.routed.decision.reason, "learned_selected")
        output = render_approved(doc, (left.routed, right.routed), (
            ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
            ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
        ))
        self.assertEqual(output.derived, "Jag mejslade upp golvet och körde bil ner till Europa.")
        self.assertEqual(output.original, doc.text)

    def test_learned_selection_does_not_authorize_unreviewed_template(self):
        doc = ContextDocument.from_text("Jag bilade genom Tyskland.")
        m, = doc.mentions("bilade")
        chosen = route_learned(doc, m, SENSES, evidence("travel"), MODEL, POLICY)
        output = render_approved(doc, [chosen.routed], [
            ExpansionTemplate("travel", "bilade", "körde bil", ("till",)),
        ])
        self.assertEqual(chosen.learned.choice, "travel")
        self.assertEqual(output.derived, doc.text)
        self.assertEqual(output.records[0].reason, "no_approved_template")

    def test_insufficient_evidence_stays_unchanged(self):
        doc = ContextDocument.from_text("Jag bilade upp.")
        m, = doc.mentions("bilade")
        gated = route_learned(doc, m, SENSES, (), MODEL, POLICY)
        self.assertIsNone(gated.learned.choice)
        self.assertIsNone(gated.routed.chosen_sense)
        self.assertEqual(render_approved(doc, [gated.routed], []).derived, doc.text)

    def test_mismatch_and_changed_source_rejected(self):
        doc = ContextDocument.from_text("Jag bilade upp golvet.")
        m, = doc.mentions("bilade")
        with self.assertRaises(ValueError):
            route_learned(doc, m, SENSES[:1], evidence("travel"), MODEL, POLICY)
        gated = route_learned(doc, m, SENSES, evidence("demolition"), MODEL, POLICY)
        other = ContextDocument.from_text("Jag bilade upp vägen.")
        with self.assertRaisesRegex(ValueError, "stale"):
            render_approved(other, [gated.routed], [])


if __name__ == "__main__":
    unittest.main()
