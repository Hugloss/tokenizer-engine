"""EXP011 preregistered marker-free source, corpus and paired-metric controls."""
from pathlib import Path
import tempfile
import unittest

from tokenizer_engine.compounds import CompoundTokenizer
from benchmark import (CAPS, FAMILIES, POLICIES, RESERVED, encode_word,
                       make_fixture, options, paired, surface_parts, training_text)


class FakeProcessor:
    def encode(self, text: str, out_type=int) -> list[int]:
        return [ord(c) for c in text]


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lexicon, cls.splits=make_fixture()
        cls.splitter=CompoundTokenizer(cls.lexicon)

    def test_unicode_reversible_and_reject_reserved_marker(self):
        for word in ("skogsväg", "arbetsplats", "snöväg"):
            self.assertEqual("".join(surface_parts(word, self.splitter)),word)
        for word in ("", "word\nother", "abc"+RESERVED+"def"):
            with self.assertRaises(ValueError):
                surface_parts(word,self.splitter)

    def test_identical_original_training_bytes_and_line_overhead(self):
        raw, a=training_text(self.splits["train"],self.lexicon,self.splitter,"raw")
        comp, b=training_text(self.splits["train"],self.lexicon,self.splitter,"components")
        self.assertEqual(a["original_word_utf8_bytes"],b["original_word_utf8_bytes"])
        self.assertEqual(a["line_utf8_bytes"],b["line_utf8_bytes"])
        self.assertEqual(a["source_words"],b["source_words"])
        self.assertGreater(b["lines"],a["lines"])
        self.assertEqual(b["file_bytes_including_newlines"]-a["file_bytes_including_newlines"],
                         b["extra_newline_bytes"])
        self.assertNotIn(RESERVED,comp)
        self.assertGreater(len(comp),len(raw))

    def test_only_ids_needed_to_reconstruct_utf8_from_component_route(self):
        p=FakeProcessor()
        for row in self.splits["test"]:
            ids,k=encode_word(row.word,p,self.splitter,"components")
            self.assertEqual("".join(chr(i) for i in ids),row.word)
            self.assertEqual(k,len(surface_parts(row.word,self.splitter)))
            self.assertEqual(ids,encode_word(row.word,p,self.splitter,"whole")[0])

    def test_matched_caps_and_no_special_markers(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)
            for family in FAMILIES:
                for cap in CAPS:
                    cfg=options(family,cap,path/"train",path/"model")
                    self.assertEqual(cfg["num_threads"],2)
                    self.assertEqual(cfg["vocab_size"],cap)
                    self.assertTrue(cfg["byte_fallback"])
                    self.assertNotIn("user_defined_symbols",cfg)
                    self.assertFalse(cfg["add_dummy_prefix"])
        for bad in (0,True,128,999):
            with self.assertRaises(ValueError):
                options("bpe",bad,Path("x"),Path("y"))

    def test_paired_metric_counts_and_signed_deltas(self):
        l=[{"source_id":"a","group":"x","tokens":5},
           {"source_id":"b","group":"y","tokens":4},
           {"source_id":"c","group":"y","tokens":2}]
        r=[{"source_id":"a","group":"x","tokens":3},
           {"source_id":"b","group":"y","tokens":7},
           {"source_id":"c","group":"y","tokens":2}]
        s=paired(l,r)
        self.assertEqual((s["gains"],s["losses"],s["ties"]),(1,1,1))
        self.assertEqual(s["right_minus_left"],1)
        self.assertEqual((s["left_tokens"],s["right_tokens"]),(11,12))
        with self.assertRaises(ValueError):
            paired(l,r[:-1])


if __name__=="__main__":
    unittest.main()
