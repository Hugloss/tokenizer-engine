"""WSD021 authored repeated-focus source isolation, not heldout sense gold."""

from collections import Counter
import os
from unittest.mock import patch
import unittest

from tokenizer_engine.contextual_frames import (
    ContextFrame, ContextFrameIndex,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from experiments.mention_local_frames.baseline import read_source
from experiments.mention_local_frames.benchmark import run


class RepeatedMentionFrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.groups=read_source()

    def test_exact_preregistered_36_source_evidence_gates(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                with patch.dict(os.environ,{"PYTHONHASHSEED":seed}):
                    result=run()
                self.assertEqual(result["n"],36)
                self.assertEqual(result["old_correct"],22)
                self.assertEqual(result["corrected_correct"],36)
                self.assertEqual(result["old_correct_preserved"],22)
                self.assertEqual(result["original_false_conflicts"],4)
                self.assertEqual(result["corrected_false_conflicts"],0)
                self.assertEqual(result["original_false_matches"],9)
                self.assertEqual(result["corrected_false_matches"],0)
                self.assertTrue(result["full_gate_passed"])
                self.assertEqual(len(result["all_original_comparisons"]),36)
                self.assertEqual(
                    result["original_case_sha256"],
                    "c0caebaf10a4eb4f1214c684f409e0db5151739589973b6cf65d38ef6ed7f29b",
                )

    def test_all_cases_retained_in_original_exact_source_order(self):
        self.assertEqual(
            [x["id"] for x in self.cases],
            [f"m021-{i:03d}" for i in range(1,37)],
        )
        self.assertEqual(
            Counter(x["rule_group"] for x in self.cases),
            {"movement_window":14,"key_before_window":8,
             "ordered_direction":6,"ordered_towel":5,"towel_blocker":3},
        )
        for c in self.cases:
            with self.subTest(case=c["id"]):
                doc=ContextDocument.from_text(c["source"])
                mention=doc.mentions(c["focus"])[c["occurrence"]]
                evidence=self.groups[c["rule_group"]].match(doc,mention)
                self.assertEqual(list(evidence.matched_senses),
                                 c["expected_senses"])
                self.assertEqual(evidence.document_sha256,doc.sha256)
                self.assertEqual(evidence.mention,mention)
                self.assertEqual(
                    doc.byte_offsets[mention.start],
                    len(doc.text[:mention.start].encode("utf-8")),
                )
                self.assertEqual(
                    doc.byte_offsets[mention.end],
                    len(doc.text[:mention.end].encode("utf-8")),
                )

    def test_cue_window_is_mention_local_and_retains_both_senses(self):
        doc=ContextDocument.from_text(
            "Eva bilade ner till Lund och Bo bilade upp köksgolvet."
        )
        a,b=doc.mentions("bilade")
        x=self.groups["movement_window"]
        first=x.match(doc,a)
        second=x.match(doc,b)
        self.assertEqual(first.matched_senses,("drive",))
        self.assertEqual(second.matched_senses,("demolish",))
        self.assertEqual(first.reason,second.reason)
        self.assertEqual(first.reason,"matched")
        self.assertEqual(first.matched_frames,("motion.drive",))
        self.assertEqual(second.matched_frames,("motion.demolish",))
        self.assertEqual(first.frames_sha256,second.frames_sha256)

    def test_empty_occurrence_cannot_borrow_next_mention_cue(self):
        doc=ContextDocument.from_text("Eva bilade och Bo bilade ner till Lund.")
        first,second=doc.mentions("bilade")
        x=self.groups["movement_window"]
        self.assertEqual(x.match(doc,first).reason,"no_match")
        self.assertEqual(x.match(doc,second).matched_senses,("drive",))

    def test_preceding_same_focus_cannot_be_borrowed_as_before_cue(self):
        doc=ContextDocument.from_text(
            "Gåtan avslöjade nyckeln och dörren dolde nyckeln."
        )
        a,b=doc.mentions("nyckeln")
        x=self.groups["key_before_window"]
        self.assertEqual(x.match(doc,a).matched_senses,("solution",))
        self.assertEqual(x.match(doc,b).matched_senses,("physical",))
        self.assertEqual(x.match(doc,b).reason,"matched")

    def test_repeated_focus_blocks_ordered_gapped_anchor_skipping(self):
        for source in (
            "Eva bilade och Bo bilade ner till Lund.",
            "Eva bilade bilade ner till Lund.",
        ):
            with self.subTest(source=source):
                doc=ContextDocument.from_text(source)
                first,second=doc.mentions("bilade")
                x=self.groups["ordered_direction"]
                self.assertEqual(x.match(doc,first).matched_senses,())
                self.assertEqual(x.match(doc,second).matched_senses,("drive",))

    def test_ordered_before_cannot_skip_past_another_focus(self):
        for source in (
            "Hon kastade in handduken och handduken låg kvar.",
            "Hon kastade in handduken handduken.",
        ):
            with self.subTest(source=source):
                doc=ContextDocument.from_text(source)
                a,b=doc.mentions("handduken")
                x=self.groups["ordered_towel"]
                self.assertEqual(x.match(doc,a).matched_senses,("give_up",))
                self.assertEqual(x.match(doc,b).matched_senses,())

    def test_blocker_from_next_focus_does_not_veto_current_frame(self):
        doc=ContextDocument.from_text(
            "Hon kastade in handduken och Bo kastade in handduken inte."
        )
        a,b=doc.mentions("handduken")
        x=self.groups["towel_blocker"]
        self.assertEqual(x.match(doc,a).matched_senses,("give_up",))
        self.assertEqual(x.match(doc,b).matched_senses,())
        self.assertEqual(x.match(doc,b).reason,"no_match")

    def test_same_spelling_different_case_still_source_barrier(self):
        doc=ContextDocument.from_text(
            "Eva bilade och Bo Bilade ner till Lund."
        )
        a,b=doc.mentions("bilade")
        x=self.groups["movement_window"]
        self.assertEqual(x.match(doc,a).matched_senses,())
        # WSD008 exact-case frame lookup is deliberately unchanged.
        self.assertEqual(x.match(doc,b).matched_senses,())

    def test_not_a_global_stop_at_any_different_word(self):
        # Existing reviewed frame gap tolerates three *other* words.
        doc=ContextDocument.from_text("Eva bilade och Bo körde ner till Lund.")
        mention=doc.mentions("bilade")[0]
        self.assertEqual(
            self.groups["ordered_direction"].match(doc,mention).matched_senses,
            ("drive",),
        )

    def test_same_occurrence_conflict_still_abstains(self):
        doc=ContextDocument.from_text("Eva bilade ner och upp.")
        mention,=doc.mentions("bilade")
        observed=self.groups["movement_window"].match(doc,mention)
        self.assertEqual(observed.reason,"conflicting_senses")
        self.assertEqual(observed.matched_senses,("demolish","drive"))
        self.assertEqual(observed.signals,())

    def test_historical_source_gaps_still_break_across_punctuation_and_lines(self):
        for source in (
            "Eva bilade, Bo bilade ner till Lund.",
            "Eva bilade. Bo bilade ner till Lund.",
            "Eva bilade\nBo bilade ner till Lund.",
            "Eva bilade\u2029Bo bilade ner till Lund.",
        ):
            with self.subTest(source=repr(source)):
                doc=ContextDocument.from_text(source)
                a,b=doc.mentions("bilade")
                x=self.groups["movement_window"]
                self.assertEqual(x.match(doc,a).matched_senses,())
                self.assertEqual(x.match(doc,b).matched_senses,("drive",))

    def test_immutable_source_frames_and_exact_unicode_spans(self):
        doc=ContextDocument.from_text("Åsa 🐎 bilade ner och Bo bilade upp.")
        a,b=doc.mentions("bilade")
        x=self.groups["movement_window"]
        self.assertEqual(x.match(doc,a).matched_senses,("drive",))
        self.assertEqual(x.match(doc,b).matched_senses,("demolish",))
        self.assertEqual(x.frames,tuple(sorted(x.frames,key=lambda f:f.frame_id)))
        self.assertEqual(len(x.source_sha256),64)
        with self.assertRaises((ValueError,TypeError)):
            x.match(doc,TextSpan(a.start,a.end,"Bilade"))

    def test_legacy_tests_remain_distinct_from_reviewed_sense_gold(self):
        # No model training or learned source semantics: only precise
        # reviewed directional source hypotheses are changed.
        self.assertEqual(len(self.groups),5)
        self.assertFalse(any(
            hasattr(frame,"gold_label") or hasattr(frame,"learned_embedding")
            for x in self.groups.values() for frame in x.frames
        ))
        self.assertEqual(sum(not x["expected_senses"] for x in self.cases),14)


if __name__=="__main__":
    unittest.main()
