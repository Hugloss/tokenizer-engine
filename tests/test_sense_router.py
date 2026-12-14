"""WSD001: context hashes, source-family correlation, safe expansion templates."""

import dataclasses
import random
import unittest
from unittest.mock import patch

from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate,
    render_approved, route_evidence,
)

CANDIDATES = (SenseCandidate("travel", "körde bil"),
              SenseCandidate("demolition", "bröt upp"))


def signals(sense, a="syntax", b="lexical"):
    return (EvidenceSignal(sense, "rule", a, 2.2, "rule text"),
            EvidenceSignal(sense, "lexicon", b, 1.0, "lexical text"))


class RouterTests(unittest.TestCase):
    def test_multiple_senses_same_surface_per_occurrence(self):
        text = "Jag bilade upp golvet och bilade ner till Europa."
        doc = ContextDocument.from_text(text)
        first, second = doc.mentions("bilade")
        d1 = route_evidence(doc, first, CANDIDATES, signals("demolition"))
        d2 = route_evidence(doc, second, CANDIDATES, signals("travel"))
        out = render_approved(doc, (d2, d1), (
            ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
            ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
        ))
        self.assertEqual(out.derived, "Jag mejslade upp golvet och körde bil ner till Europa.")
        self.assertEqual([x.reason for x in out.records], ["expanded", "expanded"])
        self.assertEqual([x.chosen_sense for x in out.records], ["demolition", "travel"])
        self.assertEqual(out.original, text)
        for record in out.records:
            self.assertEqual(text[record.mention.start:record.mention.end], "bilade")
            self.assertEqual(out.derived[record.new_start:record.new_end], record.replacement)
            self.assertEqual(out.derived.encode("utf-8")[record.new_byte_start:record.new_byte_end],
                             record.replacement.encode("utf-8"))

    def test_correlated_names_count_once(self):
        doc = ContextDocument.from_text("Jag bilade.")
        mention, = doc.mentions("bilade")
        votes = (EvidenceSignal("travel", "KB", "statistical", 2.2),
                 EvidenceSignal("travel", "AF", "statistical", 2.9),
                 EvidenceSignal("travel", "Helsinki", "statistical", 1.0))
        result = route_evidence(doc, mention, CANDIDATES, votes)
        self.assertEqual(result.decision.reason, "too_few_sources")
        self.assertEqual(result.decision.scores[0].score, 2.9)
        self.assertEqual(result.decision.scores[0].sources, ("statistical",))
        self.assertEqual(len(result.raw_signals), 3)
        self.assertEqual(len(result.collapsed_evidence), 1)

    def test_conflicting_families_fail_closed(self):
        doc = ContextDocument.from_text("Vi bilade.")
        m, = doc.mentions("bilade")
        votes = signals("travel") + signals("demolition")
        d = route_evidence(doc, m, CANDIDATES, votes)
        self.assertTrue(d.decision.abstained)
        self.assertEqual(d.decision.reason, "conflicting_evidence")
        result = render_approved(doc, (d,), (ExpansionTemplate("travel", "bilade", "körde bil"),))
        self.assertEqual(result.derived, doc.text)
        self.assertEqual(result.records[0].reason, "abstained")

    def test_stale_context_fingerprint_blocks_identical_span(self):
        a = ContextDocument.from_text("Jag bilade upp golvet.")
        b = ContextDocument.from_text("Jag bilade ner till Europa.")
        assert a.mentions("bilade")[0].start == b.mentions("bilade")[0].start
        decision = route_evidence(a, a.mentions("bilade")[0], CANDIDATES,
                                  signals("demolition"))
        with self.assertRaisesRegex(ValueError, "stale decision"):
            render_approved(b, (decision,), (ExpansionTemplate("demolition", "bilade", "mejslade"),))

    def test_no_template_or_wrong_next_word_does_not_expand(self):
        doc = ContextDocument.from_text("Vi bilade genom Tyskland.")
        m, = doc.mentions("bilade")
        d = route_evidence(doc, m, CANDIDATES, signals("travel"))
        expected = ExpansionTemplate("travel", "bilade", "körde bil", ("till",))
        output = render_approved(doc, (d,), (expected,))
        self.assertEqual(output.derived, doc.text)
        self.assertEqual(output.records[0].reason, "no_approved_template")

    def test_zero_followup_and_invalid_surface(self):
        doc = ContextDocument.from_text("Jag bilade till Europa.")
        m, = doc.mentions("bilade")
        self.assertEqual(doc.following_words(m, 0), ())
        for bad in ("", "bil ade", "bilade.", "́"):
            with self.assertRaises(ValueError):
                doc.mentions(bad)

    def test_punctuation_breaks_next_word_requirement(self):
        doc = ContextDocument.from_text("Vi bilade, upp till huset.")
        m, = doc.mentions("bilade")
        d = route_evidence(doc, m, CANDIDATES, signals("travel"))
        t = ExpansionTemplate("travel", "bilade", "körde bil", ("upp",))
        self.assertEqual(doc.following_words(m, 1), ())
        self.assertEqual(render_approved(doc, (d,), (t,)).records[0].reason,
                         "no_approved_template")

    def test_template_conflicts_are_safe(self):
        doc = ContextDocument.from_text("Jag bilade upp golvet.")
        m, = doc.mentions("bilade")
        d = route_evidence(doc, m, CANDIDATES, signals("demolition"))
        t1 = ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",))
        t2 = ExpansionTemplate("demolition", "bilade", "slog sönder", ("upp",))
        out = render_approved(doc, (d,), (t1, t2))
        self.assertEqual(out.derived, doc.text)
        self.assertEqual(out.records[0].reason, "conflicting_templates")

    def test_unicode_bytes_are_exact_and_original_untouched(self):
        original = "Åsa bilade till Europa 🐎.\x00"
        doc = ContextDocument.from_text(original)
        m, = doc.mentions("bilade")
        self.assertEqual(doc.byte_offsets[m.start], len(original[:m.start].encode("utf-8")))
        self.assertNotEqual(doc.byte_offsets[m.start], m.start)
        d = route_evidence(doc, m, CANDIDATES, signals("travel"))
        out = render_approved(doc, [d], [ExpansionTemplate("travel", "bilade", "körde bil")])
        self.assertEqual(out.derived, "Åsa körde bil till Europa 🐎.\x00")
        self.assertEqual(out.original, original)
        self.assertEqual(out.records[0].old_byte_start, len("Åsa ".encode("utf-8")))

    def test_duplicate_and_forged_mentions_fail(self):
        doc = ContextDocument.from_text("Jag bilade och bilade.")
        m, _ = doc.mentions("bilade")
        d = route_evidence(doc, m, CANDIDATES, signals("travel"))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            render_approved(doc, [d, d], ())
        invalid = dataclasses.replace(d, text_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "stale"):
            render_approved(doc, [invalid], ())

    def test_signal_validation_and_unknown_sense(self):
        doc = ContextDocument.from_text("Jag bilade.")
        m, = doc.mentions("bilade")
        for s in (EvidenceSignal("travel", "x", "x", float('nan')),
                  EvidenceSignal("travel", "x", "x", True),
                  EvidenceSignal("travel", "x", "", 1),
                  EvidenceSignal("unknown", "x", "y", 1)):
            with self.assertRaises((TypeError, ValueError)):
                route_evidence(doc, m, CANDIDATES, (s,))

    def test_invalid_templates_fail_closed(self):
        doc = ContextDocument.from_text("Jag bilade.")
        m, = doc.mentions("bilade")
        d = route_evidence(doc, m, CANDIDATES, signals("travel"))
        for t in (ExpansionTemplate("travel", "bilade", "\n"),
                  ExpansionTemplate("travel", "bilade", "x", ("bad word",)),
                  ExpansionTemplate("travel", "bilade", "x", (".",)),
                  ExpansionTemplate("travel", "bilade", " x ")):
            with self.assertRaises((TypeError, ValueError)):
                render_approved(doc, (d,), (t,))

    def test_one_source_lookahead_for_many_templates(self):
        doc = ContextDocument.from_text("Jag bilade ner till Europa.")
        mention, = doc.mentions("bilade")
        decision = route_evidence(doc, mention, CANDIDATES, signals("travel"))
        templates = tuple(ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till"))
                          for _ in range(32))
        original = ContextDocument.following_words
        calls = []
        def tracked(self, target, n):
            calls.append(n)
            return original(self, target, n)
        with patch.object(ContextDocument, "following_words", tracked):
            out = render_approved(doc, (decision,), templates)
        self.assertEqual(out.derived, "Jag körde bil ner till Europa.")
        self.assertEqual(calls, [2])  # previously 32 identical lookups

    def test_deterministic_multimention_unicode_edit_positions(self):
        randomizer = random.Random(12001)
        for _ in range(128):
            prefix = "".join(randomizer.choice(("Å", "ö", "🐎", " ", "x"))
                             for _ in range(randomizer.randint(0, 12)))
            text = prefix + " bilade och bilade." if prefix else "bilade och bilade."
            document = ContextDocument.from_text(text)
            mentions = document.mentions("bilade")
            self.assertEqual(len(mentions), 2)
            chosen = [route_evidence(document, m, CANDIDATES, signals("travel"))
                      for m in mentions]
            output = render_approved(document, chosen, (
                ExpansionTemplate("travel", "bilade", "körde bil"),))
            self.assertEqual(output.derived, text.replace("bilade", "körde bil"))
            for record in output.records:
                self.assertEqual(output.derived[record.new_start:record.new_end], "körde bil")
                self.assertEqual(output.derived.encode("utf-8")[
                    record.new_byte_start:record.new_byte_end], "körde bil".encode("utf-8"))
                self.assertEqual(text.encode("utf-8")[
                    record.old_byte_start:record.old_byte_end], b"bilade")

    def test_empty_and_unknown_word_behaviour(self):
        empty = ContextDocument.from_text("")
        self.assertEqual(empty.mentions("bilade"), ())
        doc = ContextDocument.from_text("Åsa ritar.")
        self.assertEqual(doc.mentions("bilade"), ())
        with self.assertRaises(ValueError):
            ContextDocument.from_text("\ud800")


if __name__ == "__main__":
    unittest.main()
