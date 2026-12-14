"""Frozen context, per-occurrence and leakage controls."""

import unittest
from fixture import CASES
from benchmark import CANDIDATES, global_keyword, hybrid_evidence, local_clause, run
from tokenizer_engine.sense_fusion import (
    find_mentions, render_expansions, resolve_sense, word_spans,
)


class BenchmarkTests(unittest.TestCase):
    def test_authored_fixture_ids_splits_and_mentions(self):
        self.assertEqual(len(CASES), 38)
        self.assertEqual([sum(c.split == s for c in CASES)
                          for s in ("dev", "validation", "test")], [8, 8, 22])
        self.assertEqual(len({c.case_id for c in CASES}), len(CASES))
        for case in CASES:
            spans = find_mentions(case.text, "bilade")
            self.assertEqual(len(spans), len(case.expected), case.case_id)
            self.assertTrue(all(g in ("travel", "demolition", "ambiguous")
                                for g in case.expected))

    def test_mixed_senses_are_per_occurrence(self):
        for name in ("T09", "T10", "T21"):
            case = next(c for c in CASES if c.case_id == name)
            spans = find_mentions(case.text, "bilade")
            words = word_spans(case.text)
            choices = [resolve_sense(case.text, span, CANDIDATES,
                                     hybrid_evidence(case.text, span, words))
                       for span in spans]
            self.assertEqual(tuple(d.chosen_sense for d in choices), case.expected)
            rendered = render_expansions(case.text, choices)
            self.assertNotIn("bilade", rendered)
            self.assertNotIn("upp upp", rendered)

    def test_global_keyword_leaks_between_mentions(self):
        case = next(c for c in CASES if c.case_id == "T09")
        self.assertEqual(global_keyword(case.text), "demolition")
        self.assertEqual(case.expected, ("travel", "demolition"))

    def test_ambiguity_fails_closed(self):
        for case in CASES:
            if case.expected == ("ambiguous",):
                mention = find_mentions(case.text, "bilade")[0]
                decision = resolve_sense(case.text, mention, CANDIDATES,
                                         hybrid_evidence(case.text, mention, word_spans(case.text)))
                self.assertTrue(decision.abstained, case.case_id)
                self.assertEqual(render_expansions(case.text, [decision]), case.text)

    def test_shared_precomputed_word_spans(self):
        case = next(c for c in CASES if c.case_id == "T10")
        words = word_spans(case.text)
        m = find_mentions(case.text, "bilade")
        self.assertEqual(tuple(w.surface for w in local_clause(case.text, m[0], words))[:2],
                         ("upp", "golvet"))
        self.assertEqual(tuple(w.surface for w in local_clause(case.text, m[1], words))[:2],
                         ("ner", "till"))

    def test_receipt_metrics_and_evidence_exposed(self):
        output = run()
        by_split = output["summaries"]
        self.assertEqual(len(output["rows"]), 3 * (8 + 8 + 25))
        self.assertEqual(by_split["test"]["majority"]["mentions"], 25)
        self.assertEqual(len(output["source_sha256"]), 5)
        rows = [r for r in output["rows"] if r["arm"] == "hybrid_selective"]
        self.assertTrue(all("scores" in r and "evidence" in r for r in rows))


if __name__ == "__main__":
    unittest.main()
