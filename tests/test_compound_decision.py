"""Lexical collision abstention controls (API does not infer semantics)."""
import unittest
from tokenizer_engine.compounds import CompoundTokenizer, CompoundDecision
from tokenizer_engine.contract_io import ContractPayload, dumps, loads


class DecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=CompoundTokenizer({"klava":1000,"trana":1000,"klavatrana":1,
                                 "snö":1000,"väg":1000,"telefon":1})

    def test_known_whole_and_compound_conflict_abstains(self):
        d=self.t.decide("klavatrana")
        self.assertIsInstance(d,CompoundDecision)
        self.assertTrue(d.abstained)
        self.assertEqual(d.reason,"whole_word_vs_compound")
        self.assertTrue(d.suggested.is_compound)
        self.assertFalse(d.safe.is_compound)
        self.assertEqual(tuple(p.lexeme for p in d.safe.pieces),("klavatrana",))
        self.assertTrue(d.safe.verify_round_trip())
        self.assertTrue(d.competing_compound.is_compound)

    def test_no_semantic_intent_in_decision(self):
        d=self.t.decide("klavatrana")
        self.assertTrue(d.abstained)  # equally for intended simplex or compound
        self.assertEqual(d.safe.word,d.suggested.word)
        self.assertNotEqual(d.safe.boundaries,d.suggested.boundaries)

    def test_contract_payload_round_trip_for_downstream_consumer(self):
        # Upstream round trip only. A downstream consumer must test its own pin.
        source, decision = self.t.decide_contract("snösväg")
        payload = ContractPayload(source, (decision,))
        restored = loads(dumps(payload))
        self.assertEqual(restored, payload)
        self.assertEqual(restored.decisions[0].suggested.annotations[0].label,
                         "snö")
        self.assertEqual(restored.source.sha256, source.sha256)

    def test_unseen_linked_word_can_still_be_segmented(self):
        d=self.t.decide("snösväg")
        self.assertFalse(d.abstained)
        self.assertEqual(d.safe.boundaries,(4,))
        self.assertEqual(d.safe.byte_boundaries,(5,))
        self.assertTrue(d.safe.verify_round_trip())
        self.assertIsNone(d.whole_word)

    def test_known_unambiguous_simplex_and_unknown_not_abstained(self):
        for word,status in (("telefon","recognized"),("xyz","unknown")):
            d=self.t.decide(word)
            self.assertFalse(d.abstained)
            self.assertEqual(d.safe.status,status)
            self.assertFalse(d.safe.is_compound)
            self.assertTrue(d.safe.verify_round_trip())

    def test_uncropped_whole_evidence_when_top_k_one(self):
        d=self.t.decide("klavatrana",top_k=1)
        self.assertEqual(len(d.alternatives),1)
        self.assertIsNotNone(d.whole_word)
        self.assertEqual(d.whole_word.pieces[0].lexeme,"klavatrana")
        self.assertTrue(d.whole_word.verify_round_trip())

    def test_original_top_k_ranking_unchanged(self):
        for w in ("klavatrana","snösväg","telefon","xyz"):
            for k in (1,2,3,16):
                self.assertEqual(self.t.decide(w,top_k=k).alternatives,
                                 self.t.analyze(w,top_k=k))
        for bad in (0,-1,17,True):
            with self.assertRaises(ValueError):self.t.decide("xyz",top_k=bad)


if __name__=="__main__":unittest.main()
