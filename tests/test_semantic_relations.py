"""Authored D1 schema fixtures. No lexicon accuracy claim."""
import unittest

from tokenizer_engine.semantic_relations import (
    RelationSet, SemanticRelation)


def fixture():
    return RelationSet((
        SemanticRelation("bil", "automobil", "synonym"),
        SemanticRelation("bil", "fordon", "broader"),
        SemanticRelation("bil", "väg", "related"),
        SemanticRelation("bil", "cykel", "related"),
        SemanticRelation("varm", "kall", "antonym"),
        SemanticRelation("t.ex.", "till exempel", "abbreviation"),
        SemanticRelation("bank", "kreditinstitut", "synonym",
                         context="finance", sense_id="bank.1"),
    ))


class SemanticRelationTests(unittest.TestCase):
    def test_invalid_unicode_cannot_reach_contract_export(self):
        with self.assertRaises(ValueError):
            SemanticRelation("bil", "fordon", "broader", sense_id="bil\ud800")

    def test_related_is_not_synonym(self):
        relations = fixture()
        self.assertEqual(relations.expansion_targets("bil"),
                         ("automobil",))
        related = relations.outgoing("bil", kind="related")
        self.assertEqual(len(related), 2)
        self.assertFalse(any(r.expansion_eligible for r in related))

    def test_antonym_and_hierarchy_never_expand(self):
        relations = fixture()
        self.assertEqual(relations.expansion_targets("varm"), ())
        self.assertNotIn("fordon", relations.expansion_targets("bil"))

    def test_abbreviation_expands_in_asserted_direction(self):
        relations = fixture()
        self.assertEqual(relations.expansion_targets("t.ex."),
                         ("till exempel",))
        self.assertEqual(relations.expansion_targets("till exempel"), ())

    def test_direction_and_inverse_are_separate_assertions(self):
        relation = SemanticRelation("bil", "fordon", "broader")
        inverse = relation.inverse()
        self.assertEqual((inverse.source, inverse.target, inverse.kind),
                         ("fordon", "bil", "narrower"))
        self.assertEqual(fixture().outgoing("fordon"), ())

    def test_context_scope(self):
        relations = fixture()
        self.assertEqual(relations.expansion_targets("bank"), ())
        self.assertEqual(
            relations.expansion_targets("bank", context="finance", sense_id="bank.1"),
            ("kreditinstitut",))
        self.assertEqual(
            relations.expansion_targets("bank", context="geography", sense_id="bank.1"), ())
        self.assertEqual(relations.expansion_targets("bank", context="finance"), ())
        self.assertEqual(relations.outgoing("bank", context="finance", sense_id="bank.2"), ())

    def test_scoped_assertion_and_inverse(self):
        edge = fixture().relations[-1]
        assertion = edge.to_relation_assertion()
        self.assertEqual((assertion.context, assertion.sense_id), ("finance", "bank.1"))
        with self.assertRaises(ValueError):
            edge.inverse()
        self.assertEqual(edge.inverse(sense_id="credit.1").sense_id, "credit.1")

    def test_no_transitive_closure(self):
        relations = RelationSet((
            SemanticRelation("a", "b", "synonym"),
            SemanticRelation("b", "c", "synonym"),
        ))
        self.assertEqual(relations.expansion_targets("a"), ("b",))

    def test_contract_mapping_registered(self):
        for relation in fixture().relations:
            self.assertTrue(relation.to_relation_assertion().is_registered)

    def test_invalid_relation_rejected(self):
        with self.assertRaises(ValueError):
            SemanticRelation("bil", "väg", "associated")
        with self.assertRaises(ValueError):
            SemanticRelation("bil", "bil", "related")


if __name__ == "__main__":
    unittest.main()
