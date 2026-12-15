"""WSD019 — original source-surface exposure and fixed prediction strata.

First-party synthetic original-looking Swedish focus texts only; this suite
NEVER downloads publisher data or trains/adjusts a word-sense model.
"""
from dataclasses import asdict, replace
from hashlib import sha256
import json
import unittest

from experiments.swewic_evaluation.source_preflight import read_jsonl
from experiments.swewic_lexical_exposure.exposure import (
    ExactSurfaceIndex, PairExposure, EXPOSURES, _surface,
)
from experiments.swewic_lexical_exposure import evaluate as study
from experiments.swewic_char_context.audit import (
    audit as old_wsd014_audit,
    SUMMARY as OLD_SUMMARY,
    TRACES as OLD_TRACES,
)


def entry(text1, focus1, text2, focus2, *, same):
    def item(text,focus):
        start=text.index(focus)
        return {
            "context":text,
            "word":{"text":focus,"location":{
                "start":start,"stop":start+len(focus),
            }},
        }
    return {
        "first":item(text1,focus1),
        "second":item(text2,focus2),
        "label":"same_sense" if same else "different_sense",
        "meta":{"private_oracle_note":"must_not_enter_exposure_or_receipt"},
    }


def split(name,values):
    raw=("".join(
        json.dumps(x,ensure_ascii=False)+"\n" for x in values
    )).encode("utf-8")
    return read_jsonl(
        raw,split=name,expected_sha256=sha256(raw).hexdigest(),
        expected_count=len(values),
    )


def examples():
    train=split("train",[
        entry("Åsa bilade över bron.","bilade",
              "Hon BILADE till Oslo.","BILADE",same=True),
        entry("En timmerman såg huset.","huset",
              "Flera arbetare såg husen.","husen",same=False),
    ])
    dev=split("dev",[
        entry("Vi såg bilar i skogen.","bilar",
              "De körde husen förbi.","husen",same=False),
    ])
    test=split("test",[
        entry("Vi BILADE till Europa.","BILADE",
              "Hon bilade till Norge.","bilade",same=True),
        entry("Hon bilade upp golvet.","bilade",
              "Åsa såg bilarna på vägen.","bilarna",same=False),
        entry("Vi såg bäcken rinna.","bäcken",
              "Han såg trädgården blomma.","trädgården",same=False),
        entry("I huset finns huset.","huset",
              "Alla husen står kvar.","husen",same=True),
    ])
    return train,dev,test


def row(case_id,gold,w,c,blend=None,**flags):
    return {
        "case_id":case_id,"gold_same":gold,
        "decisions":{"word_idf":w,"char_idf":c,
                     "blend_50_50":c if blend is None else blend},
        **flags,
    }


class OriginalSurfaceExposureTests(unittest.TestCase):
    def setUp(self):
        self.train,self.dev,self.test=examples()
        self.index=ExactSurfaceIndex(self.train,required_split="train")
        self.development=ExactSurfaceIndex(self.dev,required_split="dev")

    def test_exact_unicode_casefold_not_stemming_or_equivalence(self):
        self.assertEqual(_surface("BILADE"),_surface("bilade"))
        self.assertEqual(_surface("ÅSA"),"åsa")
        self.assertEqual(_surface("VÄGEN"),"vägen")
        self.assertNotEqual(_surface("huset"),_surface("husen"))
        self.assertNotEqual(_surface("bilade"),_surface("bilat"))
        self.assertNotEqual(_surface("väg"),_surface("vag"))
        with self.assertRaises(ValueError):
            _surface("\ud800")
        with self.assertRaises(ValueError):
            _surface("")
        with self.assertRaises(ValueError):
            _surface("x"*4097)

    def test_train_only_forms_exposed_as_explicit_membership_not_public_words(self):
        self.assertEqual(self.index.split,"train")
        self.assertEqual(self.index.forms_count,3)
        self.assertEqual(self.index.source_sha256,self.train.source_sha256)
        self.assertTrue(self.index.contains("bilade"))
        self.assertTrue(self.index.contains("BILADE"))
        self.assertTrue(self.index.contains("huset"))
        self.assertFalse(self.index.contains("bilar"))
        self.assertFalse(hasattr(self.index,"vocabulary"))
        self.assertFalse(hasattr(self.index,"train_forms"))
        self.assertEqual(
            self.index.describe(self.test.cases[0]).train_exposure,"both_seen")

    def test_all_three_exposure_levels_and_source_id_stability(self):
        rows=[
            self.index.describe(x,dev_index=self.development)
            for x in self.test.cases
        ]
        self.assertEqual([x.train_exposure for x in rows],
                         ["both_seen","one_seen","neither_seen","both_seen"])
        self.assertEqual([x.within_pair_same_surface for x in rows],
                         [True,False,False,False])
        self.assertEqual([x.dev_any_seen for x in rows],
                         [False,False,False,True])
        self.assertEqual([x.router_both_compatible for x in rows],
                         [True]*4)
        self.assertEqual([x.train_exposure for x in rows
                          if x.train_exposure not in EXPOSURES],[])
        self.assertEqual(self.test.cases[0].case_id,"test:1")
        self.assertIsNone(self.index.describe(
            self.dev.cases[0]).dev_any_seen)

    def test_changing_publisher_gold_cannot_change_exposure(self):
        original=self.test.cases[1]
        changed=replace(original,gold_same=not original.gold_same)
        self.assertEqual(
            self.index.describe(original,dev_index=self.development),
            self.index.describe(changed,dev_index=self.development),
        )
        self.assertEqual(self.index.forms_count,3)
        self.assertFalse(self.index.contains("bilarna"))

    def test_dev_cannot_be_substituted_for_original_train(self):
        with self.assertRaises(ValueError):
            ExactSurfaceIndex(self.dev,required_split="train")
        with self.assertRaises(ValueError):
            ExactSurfaceIndex(self.test,required_split="train")
        with self.assertRaises(ValueError):
            self.index.describe(self.test.cases[0],dev_index=self.index)
        with self.assertRaises(ValueError):
            self.index.describe(self.test.cases[0],dev_index="private")
        with self.assertRaises(ValueError):
            self.index.describe("not a parsed publisher WiCPair")

    def test_unicode_byte_offsets_and_true_focus_identity_remain_exact(self):
        original=self.test.cases[0].first
        self.assertEqual(original.mention.surface,"BILADE")
        self.assertEqual(
            original.byte_start,
            len(original.document.text[:original.mention.start].encode("utf-8")),
        )
        self.assertEqual(
            original.byte_stop,
            len(original.document.text[:original.mention.end].encode("utf-8")),
        )
        self.assertEqual(self.index.describe(self.test.cases[0]),
                         self.index.describe(self.test.cases[0]))

    def test_public_evidence_dataclass_never_contains_original_forms(self):
        flags=self.index.describe(self.test.cases[0],dev_index=self.development)
        data=asdict(flags)
        self.assertEqual(set(data),{
            "train_exposure","within_pair_same_surface",
            "router_both_compatible","dev_any_seen"})
        self.assertNotIn("bilade",repr(data).casefold())
        self.assertNotIn("BILADE",repr(flags))
        self.assertTrue(all(type(x) is bool for x in (
            flags.router_both_compatible,flags.within_pair_same_surface,
            flags.dev_any_seen)))

    def test_original_subsets_do_not_misrepresent_source_eligibility(self):
        entry=self.test.cases[0]
        self.assertTrue(entry.first.router_compatible)
        self.assertTrue(entry.second.router_compatible)
        bad=entry("Vi såg bilade.","ilad",
                  "Hon bilade till landet.","bilade",same=False)
        partial=split("train",[bad]).cases[0]
        self.assertFalse(self.index.describe(partial).router_both_compatible)


class FixedOriginalDecisionScoringTests(unittest.TestCase):
    def setUp(self):
        self.rows=(
            row("test:1",True,True,True),
            row("test:2",True,False,True),
            row("test:3",False,False,True),
            row("test:4",False,True,False),
        )

    def test_full_binary_confusions_and_exact_paired_regressions(self):
        score=study.summarize(self.rows)
        self.assertEqual(score["n"],4)
        self.assertFalse(score["sufficient_descriptive_support"])
        self.assertEqual(score["models"]["word_idf"]["correct"],2)
        self.assertEqual(score["models"]["char_idf"]["correct"],3)
        self.assertEqual(score["models"]["char_idf"]["tp"],2)
        self.assertEqual(score["models"]["char_idf"]["tn"],1)
        self.assertEqual(score["models"]["char_idf"]["fp"],1)
        self.assertEqual(score["models"]["char_idf"]["fn"],0)
        self.assertEqual(score["paired_char_vs_word"],{
            "n":4,"both_correct":1,"word_only_correct":1,
            "char_only_correct":2,"both_wrong":0,
            "char_minus_word_correct":1,
        })

    def test_three_fixed_strata_cover_original_source_without_loss(self):
        rows=tuple(dict(x,train_exposure=name) for x,name in zip(
            self.rows,("both_seen","one_seen","neither_seen","both_seen")))
        strata=study._group(rows,"train_exposure",EXPOSURES)
        self.assertEqual(set(strata),set(EXPOSURES))
        self.assertEqual([strata[name]["n"] for name in EXPOSURES],
                         [2,1,1])
        self.assertEqual(sum(x["n"] for x in strata.values()),4)
        with self.assertRaises(ValueError):
            study._group(rows,"train_exposure",("both_seen",))

    def test_empty_and_one_class_strata_keep_null_balanced_metric(self):
        self.assertIsNone(study.summarize(())["models"][
            "char_idf"]["balanced_accuracy"])
        positives=tuple(x for x in self.rows if x["gold_same"])
        self.assertIsNone(study.summarize(positives)["models"][
            "word_idf"]["different_recall"])
        self.assertFalse(study.summarize(positives)[
            "sufficient_descriptive_support"])
        self.assertEqual(study.summarize(())["paired_char_vs_word"]["n"],0)
        with self.assertRaises(TypeError):
            study.summarize("not a source case collection")

    def test_identical_source_gold_is_never_model_feature_or_policy(self):
        self.assertEqual(study.MODEL_NAMES,("word_idf","char_idf","blend_50_50"))
        self.assertEqual(study.MIN_STRATUM_N,30)
        self.assertEqual(study.MIN_STRATUM_LABEL,10)
        self.assertEqual(study.CLEAN_EXCLUDED,"test:455")
        self.assertEqual(study.RECEIPT_SCOPE,
                         "original_publisher_exposure_post_existing_test_descriptive")
        self.assertEqual(len(study.SOURCE_PATHS),5)

    def test_historical_WSD014_redacted_receipt_preflight_without_publisher(self):
        original=json.loads(OLD_SUMMARY.read_text(encoding="utf-8"))
        traces=json.loads(OLD_TRACES.read_text(encoding="utf-8"))
        source_audit=old_wsd014_audit(original,traces)
        self.assertEqual(source_audit["baseline_clean_correct"],542)
        self.assertEqual(source_audit["char_clean_correct"],569)
        self.assertEqual(traces["source_zip_sha256"],
                         original["source_zip_sha256"])
        self.assertEqual(len(traces["complete_dev_trace"]),500)
        self.assertEqual(len(traces["complete_test_trace"]),1000)

    def test_source_alignment_rejects_modified_existing_gold_and_case_ids(self):
        train,dev,test=examples()
        old={
            "source_zip_sha256":study.publisher.ZIP_SHA256,
            "complete_dev_trace":[{
                "case_id":dev.cases[0].case_id,
                "gold_same":dev.cases[0].gold_same,
                "decisions":{name:False for name in study.MODEL_NAMES},
            }],
            "complete_test_trace":[{
                "case_id":case.case_id,"gold_same":case.gold_same,
                "decisions":{name:False for name in study.MODEL_NAMES},
            } for case in test.cases],
        }
        study._validate_original_trace({"dev":dev,"test":test},old)
        old["complete_test_trace"][0]["gold_same"]=False
        with self.assertRaises(ValueError):
            study._validate_original_trace({"dev":dev,"test":test},old)


if __name__=="__main__":
    unittest.main()
