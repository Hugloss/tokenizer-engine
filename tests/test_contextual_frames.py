"""Authored behavioral tests only: not held-out Swedish semantic accuracy."""

from dataclasses import replace
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
from tokenizer_engine.sense_fusion import SenseCandidate, TextSpan
from tokenizer_engine.sense_router import ContextDocument, render_approved, route_evidence
from experiments.sense_lexicon.fixture import build_toy

PROV = "WSD008:first-party-authored-diagnostic"


def frame(name, sense, focus, **kwargs):
    return ContextFrame(name, sense, focus, "reviewed_context", PROV, **kwargs)


class ContextualFrameTests(unittest.TestCase):
    def test_repeated_same_form_selects_different_senses_by_local_context(self):
        doc = ContextDocument.from_text(
            "Jag bilade ner till Italien, men min bror bilade upp badrumsgolvet.")
        first, second = doc.mentions("bilade")
        index = ContextFrameIndex((
            frame("bila.travel", "drive", "bilade", after=("ner", "till")),
            frame("bila.break", "demolish", "bilade", after=("upp",),
                  cue_after_any=("badrumsgolvet", "källargolvet")),
        ))
        a, b = index.match(doc, first), index.match(doc, second)
        self.assertEqual((a.matched_senses, b.matched_senses),
                         (("drive",), ("demolish",)))
        choices = (SenseCandidate("drive", "körde bil"),
                   SenseCandidate("demolish", "mejslade"))
        self.assertEqual(route_evidence(doc, first, choices, a.signals,
                                        min_sources=1).chosen_sense, "drive")
        self.assertEqual(route_evidence(doc, second, choices, b.signals,
                                        min_sources=1).chosen_sense, "demolish")
        # Default WSD001 policy does not mistake a single frame family for two.
        self.assertIsNone(route_evidence(doc, first, choices, a.signals).chosen_sense)

    def test_metaphor_and_literal_contrast_with_intervening_pronoun(self):
        index = ContextFrameIndex((
            frame("handduk.give_up", "give_up", "handduken",
                  before=("kastade", "in"), max_gap=1,
                  cue_after_any=("avslutade",), block_after_any=("inte",)),
            frame("handduk.literal", "towel_literal", "handduken",
                  before=("kastade", "in"), max_gap=1,
                  cue_after_any=("tvättkorgen",)),
        ))
        cases = (
            ("När kraven ökade kastade han in handduken och avslutade projektet.",
             "give_up"),
            ("Efter simningen kastade han in handduken i tvättkorgen.",
             "towel_literal"),
            ("Han kastade in handduken men avslutade inte projektet.", None),
            ("Han kastade, efter betänketid, in handduken och avslutade projektet.", None),
            ("Han kastade in handduken. Sen avslutade han projektet.", None),
            ("Hon lade handduken på stolen och avslutade projektet.", None),
        )
        for sentence, expected in cases:
            with self.subTest(sentence=sentence):
                doc = ContextDocument.from_text(sentence)
                result = index.match(doc, doc.mentions("handduken")[0])
                self.assertEqual(result.matched_senses, () if expected is None else (expected,))

    def test_conflicting_context_frames_abstain_without_invented_consensus(self):
        a = frame("frame.a", "sense.a", "fötter", before=("kalla",))
        b = frame("frame.b", "sense.b", "fötter", before=("kalla",))
        doc = ContextDocument.from_text("Hon fick kalla fötter.")
        result = ContextFrameIndex((a, b)).match(doc, doc.mentions("fötter")[0])
        self.assertEqual(result.reason, "conflicting_senses")
        self.assertEqual(result.matched_senses, ("sense.a", "sense.b"))
        self.assertEqual(result.signals, ())
        self.assertEqual(result.matched_frames, ("frame.a", "frame.b"))

    def test_correlated_rules_from_same_family_emit_only_one_vote(self):
        doc = ContextDocument.from_text("Jag bilade ner till Europa.")
        index = ContextFrameIndex((
            frame("travel.a", "drive", "bilade", after=("ner",), strength=1.0),
            frame("travel.b", "drive", "bilade", after=("ner", "till"), strength=2.3),
        ))
        match = index.match(doc, doc.mentions("bilade")[0])
        self.assertEqual(len(match.matched_frames), 2)
        self.assertEqual(len(match.signals), 1)
        self.assertEqual(match.signals[0].strength, 2.3)
        self.assertEqual(match.signals[0].provider, "travel.b")

    def test_compound_lexemes_match_linker_not_unreviewed_surface(self):
        doc = ContextDocument.from_text("Vi följde en skogsväg genom regnet.")
        word, = doc.mentions("skogsväg")
        index = ContextFrameIndex((
            frame("road.structure", "forest_road", "skogsväg",
                  compound_lexemes=("skog", "väg")),
        ))
        observed = CompoundTokenizer({"skog": 20, "väg": 20}).decide("skogsväg")
        self.assertTrue(observed.safe.is_compound)
        self.assertEqual(tuple(p.lexeme for p in observed.safe.pieces), ("skog", "väg"))
        self.assertEqual(index.match(doc, word).reason, "no_match")
        self.assertEqual(index.match(doc, word, compound=observed).matched_senses,
                         ("forest_road",))
        known = CompoundTokenizer({"skog": 20, "väg": 20, "skogsväg": 30}).decide("skogsväg")
        self.assertTrue(known.abstained)
        self.assertEqual(index.match(doc, word, compound=known).reason, "no_match")
        other = CompoundTokenizer({"skog": 20, "väg": 20}).decide("skogsväg")
        with self.assertRaisesRegex(ValueError, "different word"):
            index.match(doc, word, compound=replace(other, word="another"))

    def test_direct_reviewed_synonym_only_after_context_bound_sense(self):
        lexicon = build_toy()
        index = ContextFrameIndex((
            frame("device.mouse", "mus.device", "mus", after=("i", "datorn")),
        ))
        senses = tuple(SenseCandidate(s.sense_id, s.gloss) for s in lexicon.lookup("mus"))
        self.assertEqual(len(senses), 2)
        true = ContextDocument.from_text("Jag använder mus i datorn.")
        mention, = true.mentions("mus")
        matched = index.match(true, mention)
        selection = route_evidence(true, mention, senses, matched.signals, min_sources=1)
        self.assertEqual(selection.chosen_sense, "mus.device")
        output = render_approved(true, (selection,), lexicon.approved_templates("mus.device", "mus"))
        self.assertEqual(output.derived, "Jag använder datormus i datorn.")
        self.assertEqual(output.original, true.text)
        self.assertEqual(output.records[0].reason, "expanded")
        false = ContextDocument.from_text("Jag såg en mus i buren.")
        fm, = false.mentions("mus")
        no_match = index.match(false, fm)
        abstained = route_evidence(false, fm, senses, no_match.signals, min_sources=1)
        self.assertIsNone(abstained.chosen_sense)
        self.assertEqual(render_approved(false, (abstained,),
                                         lexicon.approved_templates("mus.device", "mus")).derived,
                         false.text)
        self.assertEqual(lexicon.synonyms("mus.animal"), ())

    def test_exact_unicode_source_spans_and_repeated_occurrences(self):
        doc = ContextDocument.from_text("Åsa bilade ner till Europa; Åsa bilade upp golvet. 🐎")
        first, second = doc.mentions("bilade")
        idx = ContextFrameIndex((frame("travel", "drive", "bilade", after=("ner", "till")),))
        self.assertEqual(idx.match(doc, first).reason, "matched")
        self.assertEqual(idx.match(doc, second).reason, "no_match")
        self.assertEqual(doc.byte_offsets[first.start], len(doc.text[:first.start].encode("utf-8")))
        with self.assertRaises(ValueError):
            idx.match(doc, TextSpan(first.start, first.end, "Bilade"))

    def test_backtracking_with_repeated_anchor_tokens(self):
        doc = ContextDocument.from_text("Hon hade hade en hand med i spelet.")
        index = ContextFrameIndex((frame("hand", "involvement", "hand",
                                         before=("hade", "en"), max_gap=1),))
        result = index.match(doc, doc.mentions("hand")[0])
        self.assertEqual(result.matched_senses, ("involvement",))

    def test_immutable_reproducible_indexes_and_validation(self):
        a = frame("alpha", "sense.a", "bilade", after=("ner",))
        b = frame("beta", "sense.b", "bilade", after=("upp",))
        x = ContextFrameIndex((a, b))
        y = ContextFrameIndex((b, a))
        self.assertEqual(x.source_sha256, y.source_sha256)
        self.assertEqual(len(x.source_sha256), 64)
        with self.assertRaises((AttributeError, TypeError)):
            x.source_sha256 = "changed"
        with self.assertRaises(TypeError):
            x.by_focus["x"] = ()
        for broken in (
            replace(a, focus="two words"),
            replace(a, frame_id="\ud800"),
            replace(a, strength=float("nan")),
            replace(a, strength=True),
            replace(a, max_gap=4),
            replace(a, cue_window=0),
            replace(a, after=("has a space",)),
            replace(a, cue_after_any=("upp",), block_after_any=("upp",)),
            replace(a, after=(), before=()),
            replace(a, compound_lexemes=("skog",)),
        ):
            with self.subTest(broken=repr(broken)):
                with self.assertRaises((ValueError, TypeError)):
                    ContextFrameIndex((broken,))
        with self.assertRaisesRegex(ValueError, "duplicate frame"):
            ContextFrameIndex((a, a))
        with self.assertRaises(ValueError):
            ContextFrameIndex(())


if __name__ == "__main__":
    unittest.main()
