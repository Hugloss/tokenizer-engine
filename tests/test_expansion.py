"""Authored D3 fixtures incl. losing-baseline contrast."""
import unittest

from tokenizer_engine.expansion import expand, expand_unconditional_baseline
from tokenizer_engine.semantic_relations import RelationSet, SemanticRelation


def fixture():
    return RelationSet((
        SemanticRelation("bil", "automobil", "synonym"),
        SemanticRelation("bil", "fordon", "broader"),
        SemanticRelation("bil", "väg", "related"),
        SemanticRelation("fordon", "transport", "related"),
        SemanticRelation("varm", "kall", "antonym"),
        SemanticRelation("bank", "kreditinstitut", "synonym",
                         context="finance"),
    ))


class ExpansionTests(unittest.TestCase):
    def test_abstention_names_the_unmatched_scope(self):
        edge = SemanticRelation("bank", "strand", "synonym",
                                context="geography", sense_id="river")
        relations = RelationSet((edge,))
        self.assertEqual(expand(relations, "bank", sense_id="river").reason,
                         "eligible_only_in_other_context")
        for sense in (None, "money"):
            result = expand(relations, "bank", context="geography", sense_id=sense)
            self.assertEqual(result.status, "abstained")
            self.assertEqual(result.reason, "eligible_only_in_other_sense")

    def test_relations_are_stable_across_lookup_and_expansion(self):
        edge = SemanticRelation("bil", "automobil", "synonym")
        relations = RelationSet(iter([edge]))
        for _ in range(2):
            self.assertEqual(relations.outgoing("bil"), (edge,))
            self.assertEqual(expand(relations, "bil").expanded, ("bil", "automobil"))

    def test_sense_scope_and_unconditional_baseline(self):
        relations = RelationSet((
            SemanticRelation("bank", "bank", "synonym"),
            SemanticRelation("bank", "strand", "synonym", sense_id="river"),
        ))
        self.assertEqual(expand(relations, "bank").status, "abstained")
        self.assertEqual(expand(relations, "bank", sense_id="money").expanded, ("bank",))
        self.assertEqual(expand(relations, "bank", sense_id="river").expanded,
                         ("bank", "strand"))
        self.assertEqual(expand_unconditional_baseline(relations, "bank"), ("bank", "strand"))

    def test_selective_expansion_only_eligible(self):
        result = expand(fixture(), "bil")
        self.assertEqual(result.status, "expanded")
        self.assertEqual(result.expanded, ("bil", "automobil"))

    def test_unconditional_baseline_expands_everything_and_loses(self):
        baseline = expand_unconditional_baseline(fixture(), "bil")
        self.assertIn("fordon", baseline)
        self.assertIn("väg", baseline)
        self.assertIn("transport", baseline)  # transitive drift
        self.assertGreater(len(baseline),
                           len(expand(fixture(), "bil").expanded))

    def test_antonym_only_abstains(self):
        result = expand(fixture(), "varm")
        self.assertEqual(result.status, "abstained")
        self.assertEqual(result.expanded, ("varm",))

    def test_context_scoped_synonym_abstains_unscoped(self):
        self.assertEqual(expand(fixture(), "bank").status, "abstained")
        scoped = expand(fixture(), "bank", context="finance")
        self.assertEqual(scoped.expanded, ("bank", "kreditinstitut"))

    def test_no_evidence(self):
        result = expand(fixture(), "okänt")
        self.assertEqual(result.status, "no_evidence")
        self.assertEqual(result.expanded, ("okänt",))


if __name__ == "__main__":
    unittest.main()
