"""EXP012 preregistered matched-byte hybrid training and routing controls."""
from pathlib import Path
import tempfile
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from benchmark import (CAPS,FAMILIES,MODES,POLICIES,mixed_training_text,
                       reference,route_ids)


class FakeProcessor:
    def encode(self,text,out_type=int):
        # Prefer two independently encoded pieces for this constructed case.
        if text=="skogsväg":
            return [100]*5
        if text=="skogs":
            return [101]
        if text=="väg":
            return [102]
        return [ord(c) for c in text]


class HybridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lexicon,cls.splits=reference.make_fixture()
        cls.splitter=CompoundTokenizer(cls.lexicon)

    def test_equal_original_training_bytes_and_fixed_half_split(self):
        raw,a=mixed_training_text(self.splits["train"],self.lexicon,self.splitter,"raw")
        mixed,b=mixed_training_text(self.splits["train"],self.lexicon,self.splitter,"hybrid")
        self.assertEqual(a["original_utf8_bytes"],b["original_utf8_bytes"])
        self.assertEqual(a["source_words"],b["source_words"])
        self.assertEqual(a["segmented_repetitions"],0)
        self.assertEqual(b["segmented_repetitions"],4)
        self.assertGreater(b["training_lines"],a["training_lines"])
        self.assertEqual(b["prepared_utf8_bytes"]-a["prepared_utf8_bytes"],
                         b["added_newline_bytes"])
        self.assertNotEqual(raw,mixed)

    def test_routing_prefers_shorter_valid_id_sequence(self):
        t=CompoundTokenizer({"skog":20,"väg":20})
        routes=route_ids("skogsväg",FakeProcessor(),t)
        self.assertEqual(set(routes),set(MODES))
        self.assertEqual(routes["whole"][2],"whole")
        self.assertEqual(routes["components"][2],"components")
        self.assertEqual(routes["adaptive"][2],"components")
        self.assertEqual(len(routes["adaptive"][0]),2)
        self.assertEqual(len(routes["whole"][0]),5)

    def test_ties_choose_whole_without_sidecar(self):
        class Tie:
            def encode(self,text,out_type=int):
                return [ord(c) for c in text]
        for row in self.splits["test"][:30]:
            chosen=route_ids(row.word,Tie(),self.splitter)
            self.assertEqual(chosen["adaptive"][2],"whole")
            self.assertEqual(chosen["adaptive"][0],chosen["whole"][0])
            self.assertEqual(len(chosen["adaptive"][0]),
                             min(len(chosen["whole"][0]),len(chosen["components"][0])))

    def test_frozen_options_and_admission(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)
            for family in FAMILIES:
                for cap in CAPS:
                    options=reference.options(family,cap,path/"train",path/"model")
                    self.assertEqual(options["vocab_size"],cap)
                    self.assertEqual(options["num_threads"],2)
                    self.assertTrue(options["byte_fallback"])
                    self.assertNotIn("user_defined_symbols",options)
        with self.assertRaises(ValueError):
            mixed_training_text(self.splits["train"],self.lexicon,self.splitter,"unsupported")

    def test_full_form_split_integrity(self):
        ids={k:{r.word for r in rows} for k,rows in self.splits.items()}
        for i,k in enumerate(ids):
            for m in list(ids)[i+1:]:
                self.assertFalse(ids[k]&ids[m])
        self.assertEqual(len(ids["test"]),93)


if __name__=="__main__":
    unittest.main()
