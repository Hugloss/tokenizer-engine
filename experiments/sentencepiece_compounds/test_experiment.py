"""EXP010 pre-fit corpus, marker and budget controls (no model fits)."""
from pathlib import Path
import tempfile
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from benchmark import (BUDGETS,MARKER,MODELS,POLICIES,TRAIN_REPETITIONS,
                       build_training_text,insert_markers,make_fixture,trainer_options)


class SentencePieceExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lexicon,cls.splits=make_fixture()
        cls.compound=CompoundTokenizer(cls.lexicon)

    def test_reserved_marker_refused_and_utf8_reversible(self):
        with self.assertRaises(ValueError):
            insert_markers("fake"+MARKER+"compound",self.compound)
        with self.assertRaises(ValueError):
            insert_markers("two\nwords",self.compound)
        custom=CompoundTokenizer({"snö":50,"väg":50})
        prepared,nb=insert_markers("snösväg",custom)
        self.assertEqual(prepared,"snös"+MARKER+"väg")
        self.assertEqual(nb,1)
        self.assertEqual(prepared.replace(MARKER,"").encode(), "snösväg".encode())

    def test_all_train_and_test_wordforms_are_disjoint(self):
        surfaces={split:{row.word for row in rows} for split,rows in self.splits.items()}
        self.assertEqual({k:len(v) for k,v in surfaces.items()},
                         {"train":122,"validation":98,"test":93})
        for i,k in enumerate(surfaces):
            for m in list(surfaces)[i+1:]:
                self.assertFalse(surfaces[k]&surfaces[m])

    def test_equal_original_training_bytes_and_explicit_sideinfo(self):
        raw,meta_raw=build_training_text(self.splits["train"],self.lexicon,self.compound,False)
        marked,meta_mark=build_training_text(self.splits["train"],self.lexicon,self.compound,True)
        self.assertEqual(meta_raw["training_sentences"], meta_mark["training_sentences"])
        self.assertEqual(meta_raw["original_utf8_bytes"],meta_mark["original_utf8_bytes"])
        self.assertEqual(meta_raw["inserted_markers"],0)
        self.assertGreater(meta_mark["inserted_markers"],0)
        self.assertEqual(meta_mark["prepared_utf8_bytes"]-meta_raw["prepared_utf8_bytes"],
                         meta_mark["markers_as_extra_text_bytes"])
        self.assertGreater(len(marked),len(raw))

    def test_frozen_trainer_options_and_symbol_cost(self):
        with tempfile.TemporaryDirectory() as dirname:
            p=Path(dirname)
            for family in MODELS:
                for budget in BUDGETS:
                    for policy in POLICIES:
                        cfg=trainer_options(family,budget,policy=="compound",p/"train",p/"model")
                        self.assertEqual(cfg["vocab_size"],budget)
                        self.assertEqual(cfg["num_threads"],2)
                        self.assertEqual(cfg["model_type"],family)
                        self.assertTrue(cfg["byte_fallback"])
                        self.assertFalse(cfg["hard_vocab_limit"])
                        self.assertEqual(cfg.get("user_defined_symbols"),[MARKER] if policy=="compound" else None)
                        self.assertFalse(cfg["add_dummy_prefix"])
        for bad in (0,True,128,999):
            with self.assertRaises(ValueError):
                trainer_options("bpe",bad,False,Path("x"),Path("y"))


if __name__=="__main__":unittest.main()
