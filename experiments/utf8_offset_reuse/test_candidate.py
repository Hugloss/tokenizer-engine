"""EXP038 exact original record, codepoint/byte, Unicode and error controls."""
import unittest
from itertools import product

from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.sense_fusion import word_spans
from experiments.utf8_offset_reuse.candidate import (
    _byte_lead_offsets, from_valid_utf8_leads, from_single_validation,
)


def structural(document):
    return (
        document.text, document.sha256, document.words,
        document.byte_offsets,
        dict(document.word_start_index),
        dict(document.surface_index),
    )


class ValidatedUtf8ReuseTests(unittest.TestCase):
    def test_exact_unicode_source_and_every_byte_offset(self):
        texts=(
            "", "a", "bilade", "åäöÅÄÖ", "Straße STRASSE straße",
            "🇸🇪🐎🙂🚀🏇️", "\x00\n\t.", "a\u0308 o\u0308 e\u0301",
            "кошка Собака тест", "東京 車 電車 カタカナ",
            "Åsa bilade till Europa. Åsa bilade upp källargolvet.",
            "🐎\x00Straße\u0308 bilade! 🚀",
            ("Åsa🐎\x00a\u0301 東京 ") * 20,
        )
        for text in texts:
            with self.subTest(text=repr(text)[:40]):
                a=ContextDocument.from_text(text)
                b=from_valid_utf8_leads(text)
                c=from_single_validation(text)
                self.assertEqual(structural(a),structural(b))
                self.assertEqual(structural(a),structural(c))
                offsets=a.byte_offsets
                self.assertEqual(len(offsets),len(text)+1)
                self.assertEqual(offsets[0],0)
                self.assertEqual(offsets[-1],len(text.encode("utf-8")))
                for i in range(len(text)+1):
                    self.assertEqual(offsets[i],
                                     len(text[:i].encode("utf-8")))

    def test_original_casefold_indexes_and_word_segmentation(self):
        text="Straße STRASSE straße bilade BILADE 🐎\x00."
        for doc in (ContextDocument.from_text(text),
                    from_valid_utf8_leads(text),
                    from_single_validation(text)):
            self.assertEqual(doc.words,word_spans(text))
            self.assertEqual(len(doc.mentions("strasse")),3)
            self.assertEqual(len(doc.mentions("bilade")),2)
            self.assertEqual(doc.surface_index["strasse"],doc.mentions("Straße"))
            with self.assertRaises(TypeError):
                doc.word_start_index[0]=1

    def test_strict_invalid_source_handling(self):
        for bad in (None,1,b"bytes",[],object(),"\ud800",
                    "bad\udfff", "pair\ud800\udc00"):
            for fn in (ContextDocument.from_text,
                       from_valid_utf8_leads,from_single_validation):
                with self.subTest(source=repr(bad),fn=fn),self.assertRaises(
                    (TypeError,ValueError)
                ):
                    fn(bad)

    def test_utf8_continuation_byte_rule_for_all_unicode_widths(self):
        for text in ("", "a","é","€","🐎","aé€🐎","\x00\u0308🇸🇪"):
            raw=text.encode("utf-8")
            self.assertEqual(_byte_lead_offsets(raw),
                             tuple(len(text[:i].encode("utf-8"))
                                   for i in range(len(text)+1)))

    def test_empty_source_is_valid_and_keeps_final_zero_endpoint(self):
        a,b,c=(fn("") for fn in (
            ContextDocument.from_text,
            from_valid_utf8_leads,
            from_single_validation,
        ))
        self.assertEqual(structural(a),structural(b))
        self.assertEqual(structural(b),structural(c))
        self.assertEqual(a.byte_offsets,(0,))
        self.assertEqual(a.words,())


if __name__=="__main__":
    unittest.main()
