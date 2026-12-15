"""WSD016 train-only source-verified fusion and DEV-only audit controls.

All synthetic rows are first-party fixtures. Real publisher sentences and
test data are NOT included in this repository or unittest suite.
"""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
import math
from unittest.mock import patch
import unittest
import zipfile

from experiments.swewic_evaluation import inspect_publisher_zip as publisher
from experiments.swewic_evaluation.source_preflight import (
    WiCPair, ReadSplit, read_jsonl,
)
from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, fit_logistic,
)
from experiments.swewic_char_context.model import CharContextCompiler
from experiments.swewic_feature_fusion import model, evaluate as exp


def row(first, second, *, same, term="bilade"):
    def focus(text):
        start=text.index(term)
        return {
            "context":text,
            "word":{"text":term,"location":{
                "start":start,"stop":start+len(term),
            }},
        }
    return {
        "first":focus(first),
        "second":focus(second),
        "label":"same_sense" if same else "different_sense",
        "meta":{"test_only_hypothesis":"not_a_numeric_feature"},
    }


def split(name, rows):
    content=("".join(
        json.dumps(x,ensure_ascii=False)+"\n" for x in rows
    )).encode("utf-8")
    return read_jsonl(
        content, split=name, expected_sha256=sha256(content).hexdigest(),
        expected_count=len(rows),
    )


def train_source():
    return split("train", [
        row("Vi bilade genom skogsvägen.",
            "Jag bilade över skogsvägar.",same=True),
        row("De bilade upp byggmaterialet.",
            "Hon bilade till Åbo.",same=False),
        row("Jag bilade till Västerås.",
            "De bilade ner till Europa.",same=True),
        row("Byggaren bilade bort betongen.",
            "Hon bilade genom Norge.",same=False),
    ])


def dev_source(n=500):
    return split("dev", [
        row(f"Åsa bilade till byn med vän nummer{i}.",
            f"Byggaren bilade upp golvet nummer{i}.",
            same=bool(i%2))
        for i in range(1,n+1)
    ])


class FusedTrainOnlyUnitTests(unittest.TestCase):
    def setUp(self):
        self.train=train_source()
        self.dev=dev_source(4)
        self.word=ContextFeatureCompiler(self.train)
        self.char=CharContextCompiler(self.train,self.word)

    def test_feature_eight_uses_original_prepared_word_and_char_evidence(self):
        self.assertEqual(len(model.FEATURE_ORDER),8)
        pair=self.dev.cases[0]
        vector=model.pair_features(pair,self.word,self.char)
        self.assertEqual(len(vector),8)
        self.assertEqual(vector[:7],self.word.pair_features(pair))
        self.assertEqual(vector[-1],self.char.score_pair(pair))
        self.assertTrue(all(0 <= value <= 1 for value in vector))
        self.assertEqual(self.word.train_source_sha256,
                         self.char.train_source_sha256)
        self.assertIs(
            self.char.grams_for(pair.first),self.char.grams_for(pair.first))

    def test_original_train_only_fit_is_deterministic_and_read_only(self):
        old_word_sha=self.word.feature_inventory_sha256
        old_char_sha=self.char.feature_inventory_sha256
        old_idf=dict(self.char.idf)
        a=model.fit_train_only(self.train,self.word,self.char)
        b=model.fit_train_only(self.train,self.word,self.char)
        self.assertEqual(a,b)
        self.assertEqual(len(a.weights),9)
        self.assertEqual(len(a.fit_sha256),64)
        self.assertEqual(a.train_source_sha256,self.train.source_sha256)
        self.assertEqual(a.word_feature_sha256,old_word_sha)
        self.assertEqual(a.char_feature_sha256,old_char_sha)
        self.assertEqual(dict(self.char.idf),old_idf)
        self.assertEqual(self.word.feature_inventory_sha256,old_word_sha)
        self.assertEqual(self.char.feature_inventory_sha256,old_char_sha)
        self.assertTrue(0 <= a.predict_proba(
            model.pair_features(self.dev.cases[0],self.word,self.char)) <= 1)

    def test_dev_gold_permutation_cannot_change_input_features_or_weights(self):
        fitted=model.fit_train_only(self.train,self.word,self.char)
        pair=self.dev.cases[0]
        other=replace(pair,gold_same=not pair.gold_same)
        self.assertEqual(
            model.pair_features(pair,self.word,self.char),
            model.pair_features(other,self.word,self.char))
        self.assertEqual(fitted,model.fit_train_only(
            self.train,self.word,self.char))
        self.assertEqual(
            fitted.predict_proba(model.pair_features(pair,self.word,self.char)),
            fitted.predict_proba(model.pair_features(other,self.word,self.char)))

    def test_dev_may_never_fit_model_or_mismatched_train_sources(self):
        with self.assertRaises((ValueError,TypeError)):
            model.fit_train_only(self.dev,self.word,self.char)
        with self.assertRaises((ValueError,TypeError)):
            model.fit_train_only(self.train,object(),self.char)
        with self.assertRaises((ValueError,TypeError)):
            model.fit_train_only(self.train,self.word,object())
        altered=replace(self.train,source_sha256="0"*64)
        with self.assertRaises(ValueError):
            model.fit_train_only(altered,self.word,self.char)
        other=train_source()
        other=replace(other,source_sha256="b"*64)
        with self.assertRaises((ValueError,TypeError)):
            model.pair_features(other.cases[0],self.word,object())

    def test_malformed_model_feature_vector_rejected(self):
        fitted=model.fit_train_only(self.train,self.word,self.char)
        valid=model.pair_features(self.train.cases[0],self.word,self.char)
        for bad in (
            valid[:-1],list(valid),
            tuple([float("nan")]+list(valid[1:])),
            tuple([1.01]+list(valid[1:])),
            tuple([True]+list(valid[1:])),
        ):
            with self.subTest(bad=repr(bad)[:70]),self.assertRaises(ValueError):
                fitted.predict_proba(bad)
        with self.assertRaises(ValueError):
            model.pair_features("not source WiCPair",self.word,self.char)

    def test_simple_binary_confusion_and_paired_corrections(self):
        cases=tuple(self.train.cases)
        proposed=(True,False,True,True)
        scored=exp.metrics(cases,proposed)
        self.assertEqual(
            (scored["tp"],scored["tn"],scored["fp"],scored["fn"]),
            (2,1,1,0))
        self.assertEqual(scored["correct"],3)
        self.assertEqual(scored["recall_same"],1.)
        self.assertEqual(scored["recall_different"],0.5)
        self.assertEqual(scored["balanced_accuracy"],0.75)
        control=(False,False,True,False)
        paired=exp.compare_corrections(cases,control,proposed)
        self.assertEqual(paired,{
            "candidate_only_correct":1,
            "baseline_only_correct":1,
            "net_candidate_gain":0,
        })
        with self.assertRaises(ValueError):
            exp.metrics(cases,(True,))
        with self.assertRaises(ValueError):
            exp.metrics(cases,("same",)*4)

    def test_fixed_grid_cutoff_selected_only_by_balanced_accuracy(self):
        cases=self.train.cases
        values=(.8,.4,.7,.2)
        cutoff,trials=exp.select_fused_cutoff(cases,values)
        self.assertIn(cutoff,exp.GRID)
        self.assertEqual(len(exp.GRID),11)
        self.assertEqual(len(trials),11)
        best=max(trials,key=lambda t:(
            t["balanced_accuracy"],t["recall_different"],t["cutoff"]))
        self.assertEqual(best["cutoff"],cutoff)
        self.assertEqual({row["cutoff"] for row in trials},set(exp.GRID))
        with self.assertRaises(ValueError):
            exp.select_fused_cutoff(cases,tuple([math.nan]+list(values[1:])))
        with self.assertRaises(ValueError):
            exp.select_fused_cutoff(cases,values[:-1])


class PublishedSourceBoundaryTests(unittest.TestCase):
    def test_frozen_hash_id_partition_and_min_class_support(self):
        dev=dev_source(500)
        selection,audit=exp.dev_partition(dev)
        self.assertEqual((len(selection),len(audit)),(276,224))
        self.assertEqual(set(selection)&set(audit),set())
        self.assertEqual(set(selection)|set(audit),set(range(500)))
        self.assertEqual(
            [sum(dev.cases[i].gold_same for i in indices)
             for indices in (selection,audit)],
            [140,110],
        )
        self.assertEqual(
            [sum(not dev.cases[i].gold_same for i in indices)
             for indices in (selection,audit)],
            [136,114],
        )
        self.assertEqual(
            (selection,audit),exp.dev_partition(dev))
        with self.assertRaises(ValueError):
            exp.dev_partition(dev_source(4))
        all_same=replace(dev,cases=tuple(
            replace(pair,gold_same=True) for pair in dev.cases),
            positive=500,negative=0)
        with self.assertRaises(ValueError):
            exp.dev_partition(all_same)

    def test_pubzip_train_dev_only_original_sha_and_no_test_member_read(self):
        # A tiny fictional ZIP with the publisher's documented member
        # *structure*, patched checksums for this UNIT TEST only. The real
        # runner always has its frozen original constants unchanged.
        train_rows=[
            row("Vi bilade till Oslo.","De bilade till Umeå.",same=True),
            row("De bilade upp golvet.","Hon bilade till Åbo.",same=False),
        ]
        dev_rows=[
            row("Jag bilade till Berlin.","Vi bilade till Paris.",same=True),
            row("Hon bilade upp väggarna.","Jag bilade ner till Rom.",same=False),
        ]
        def data(rows):
            return "".join(json.dumps(x,ensure_ascii=False)+"\n"
                           for x in rows).encode("utf-8")
        contents={
            publisher.MEMBERS["train"]:data(train_rows),
            publisher.MEMBERS["dev"]:data(dev_rows),
            publisher.MEMBERS["test"]:b"never_read_test_member",
            publisher.DOCUMENT:b"mock_pub_rights",
            "swewic/":b"",
        }
        memory=BytesIO()
        with zipfile.ZipFile(memory,"w") as archive:
            for name,raw in contents.items():
                archive.writestr(name,raw)
        raw_zip=memory.getvalue()
        counts={"train":(2,1),"dev":(2,1),"test":(1,1)}
        expected={k:len(contents[v]) for k,v in publisher.MEMBERS.items()}
        original_read=zipfile.ZipFile.read
        visited=[]
        def tracked(archive,name,*args,**kwargs):
            visited.append(name)
            return original_read(archive,name,*args,**kwargs)
        with (
            patch.object(exp,"PINNED_ZIP_BYTES",len(raw_zip)),
            patch.object(exp,"EXPECTED_TRAIN_DEV_COUNTS",(2,2)),
            patch.object(exp,"PUBLISHER_COUNTS",counts),
            patch.object(publisher,"ZIP_SHA256",sha256(raw_zip).hexdigest()),
            patch.object(publisher,"EXPECTED_BYTES",expected),
            patch.object(publisher,"EXPECTED_DOC_BYTES",
                         len(contents[publisher.DOCUMENT])),
            patch.object(publisher,"MEMBER_SHA256",{
                key:sha256(contents[path]).hexdigest()
                for key,path in publisher.MEMBERS.items()
            }),
            patch.object(exp.zipfile.ZipFile,"read",tracked),
        ):
            parts=exp.load_train_dev_only(raw_zip)
        self.assertEqual(set(parts),{"train","dev"})
        self.assertEqual(parts["train"].size,2)
        self.assertEqual(parts["dev"].size,2)
        self.assertEqual(visited,[
            publisher.MEMBERS["train"],publisher.MEMBERS["dev"]])
        self.assertNotIn(publisher.MEMBERS["test"],visited)

    def test_unapproved_publisher_bytes_fail_before_any_member_parsing(self):
        for bad in (b"",b"garbage",b"PK\x03\x04"):
            with self.subTest(raw=bad),self.assertRaises(ValueError):
                exp.load_train_dev_only(bad)
        with self.assertRaises(ValueError):
            exp.load_train_dev_only("not bytes")

    def test_no_actual_publisher_test_labels_or_test_reader_in_model_code(self):
        from inspect import getsource
        source=getsource(exp.load_train_dev_only)
        self.assertNotIn("archive.read(publisher.MEMBERS[\"test\"])",source)
        self.assertIn('for name in ("train", "dev")',source)
        self.assertEqual(exp.EXPECTED_TRAIN_DEV_COUNTS,(4486,500))
        self.assertEqual(exp.PINNED_ZIP_BYTES,601758)
        self.assertEqual(
            exp.DEV_SPLIT_SALT,"WSD016-dev-calibration-v1|")
        self.assertEqual(len(exp.GRID),11)


if __name__=="__main__":
    unittest.main()
