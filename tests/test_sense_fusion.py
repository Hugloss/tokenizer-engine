"""Public API controls for source-pinned, abstaining sense selection."""

import unittest

from tokenizer_engine.sense_fusion import (
    SenseCandidate, SenseEvidence, TextSpan, find_mentions, render_expansions,
    resolve_sense, word_spans,
)


CANDIDATES = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "mejslade"))


def choose(text, evidence, *, n=0, **kwargs):
    m = find_mentions(text, "bilade")[n]
    return resolve_sense(text, m, CANDIDATES, evidence, **kwargs)


class FusionTests(unittest.TestCase):
    def test_find_repeated_unicode_offsets_and_surface(self):
        text = "Åsa bilade upp golvet; bilade ner till Europa 🐎."
        spans = find_mentions(text, "bilade")
        self.assertEqual(len(spans), 2)
        self.assertEqual([text[x.start:x.end] for x in spans], ["bilade"] * 2)
        self.assertEqual(len(word_spans(text)), 8)

    def test_two_sources_enable_selective_paraphrase(self):
        e = (SenseEvidence("demolition", "syntax", 2.2, "direct object"),
             SenseEvidence("demolition", "lexicon", 1.0, "object material"))
        d = choose("Jag bilade upp källargolvet.", e)
        self.assertEqual(d.chosen_sense, "demolition")
        self.assertFalse(d.abstained)
        self.assertEqual(render_expansions("Jag bilade upp källargolvet.", [d]),
                         "Jag mejslade upp källargolvet.")

    def test_empty_sources_abstain_without_change(self):
        text = "Jag bilade upp."
        d = choose(text, ())
        self.assertEqual(d.reason, "no_evidence")
        self.assertTrue(d.abstained)
        self.assertEqual(render_expansions(text, (d,)), text)

    def test_same_source_does_not_votestuff(self):
        evidence = tuple(SenseEvidence("travel", "repeated", 2.0) for _ in range(10))
        d = choose("Jag bilade.", evidence)
        self.assertEqual(d.reason, "too_few_sources")
        self.assertEqual(d.scores[0].score, 2.0)
        self.assertEqual(d.scores[0].sources, ("repeated",))

    def test_provider_caps_and_conflict_abstention(self):
        e = (SenseEvidence("travel", "p1", 80.0),
             SenseEvidence("travel", "p2", 80.0),
             SenseEvidence("demolition", "q1", 3.0),
             SenseEvidence("demolition", "q2", 3.0))
        d = choose("Jag bilade.", e)
        self.assertEqual(d.reason, "conflicting_evidence")
        self.assertEqual([s.score for s in d.scores], [6.0, 6.0])

    def test_insufficient_margin_and_score(self):
        e = (SenseEvidence("travel", "p1", 0.6), SenseEvidence("travel", "p2", 0.6))
        self.assertEqual(choose("Jag bilade.", e).reason, "low_support")
        e = (SenseEvidence("travel", "p1", 2), SenseEvidence("travel", "p2", 1),
             SenseEvidence("demolition", "q1", 2), SenseEvidence("demolition", "q2", 0.8))
        self.assertEqual(choose("Jag bilade.", e).reason, "conflicting_evidence")

    def test_stale_and_overlapping_mentions_fail_closed(self):
        text = "Jag bilade och bilade."
        d1 = choose(text, (SenseEvidence("travel", "a", 2), SenseEvidence("travel", "b", 2)))
        d2 = choose(text, (SenseEvidence("demolition", "a", 2), SenseEvidence("demolition", "b", 2)), n=1)
        self.assertEqual(render_expansions(text, (d2, d1)), "Jag körde bil och mejslade.")
        with self.assertRaises(ValueError):
            render_expansions("Jag biladet", (d1,))
        with self.assertRaises(ValueError):
            render_expansions(text, (d1, d1))
        with self.assertRaises(ValueError):
            resolve_sense(text, TextSpan(4, 7, "bil"), CANDIDATES, ())

    def test_reject_unknown_sense_and_malformed_policy(self):
        for evidence in ((SenseEvidence("other", "a", 2),),
                         (SenseEvidence("travel", "a", float("nan")),),
                         (SenseEvidence("travel", "", 1),),
                         (SenseEvidence("travel", "a", True),)):
            with self.assertRaises(ValueError):
                choose("Jag bilade.", evidence)
        for kwargs in ({"min_sources": True}, {"min_score": -1},
                       {"min_margin": float("inf")}, {"per_source_cap": 0}):
            with self.assertRaises(ValueError):
                choose("Jag bilade.", (), **kwargs)

    def test_bad_text_and_ambiguous_candidate_ids(self):
        with self.assertRaises(ValueError):
            find_mentions("A\ud800", "bilade")
        with self.assertRaises(ValueError):
            resolve_sense("Jag bilade.", find_mentions("Jag bilade.", "bilade")[0],
                              (SenseCandidate("a", "x"),), ())


if __name__ == "__main__":
    unittest.main()
