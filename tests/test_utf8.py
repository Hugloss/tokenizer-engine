import os
from pathlib import Path
import subprocess
import sys
import unittest

import tokenizer_engine
from tokenizer_engine import decode_utf8, encode_utf8


class Utf8Tests(unittest.TestCase):
    def test_roundtrip_full_unicode_examples(self):
        for text in ("", "\0", "räksmörgås", "A\0 B\n\t", "a\u0308", "中文", "🐎👩\u200d💻", "مرحبا"):
            with self.subTest(text=text):
                encoded = encode_utf8(text)
                self.assertEqual(decode_utf8(encoded.ids), text)
                self.assertEqual(bytes(encoded.ids), text.encode("utf-8"))
                self.assertEqual(len(encoded.codepoint_byte_offsets), len(text) + 1)
                self.assertEqual(encoded.codepoint_byte_offsets[0], 0)
                self.assertEqual(encoded.codepoint_byte_offsets[-1], len(encoded.ids))

    def test_offsets_index_codepoint_boundaries(self):
        text = "Aåa\u0308界🐎\0"
        encoded = encode_utf8(text)
        self.assertEqual(encoded.codepoint_byte_offsets, (0, 1, 3, 4, 6, 9, 13, 14))
        for index, character in enumerate(text):
            start, end = encoded.codepoint_byte_offsets[index:index + 2]
            self.assertEqual(decode_utf8(encoded.ids[start:end]), character)

    def test_no_normalization_unknown_collapse_or_padding_collision(self):
        self.assertNotEqual(encode_utf8("å").ids, encode_utf8("a\u030a").ids)
        self.assertNotEqual(encode_utf8("界").ids, encode_utf8("🐎").ids)
        self.assertEqual(encode_utf8("\0").ids, (0,))
        self.assertEqual(encode_utf8("").codepoint_byte_offsets, (0,))

    def test_invalid_unicode_and_byte_ids_rejected(self):
        for text in ("\ud800", "\udfff", "x\ud800y"):
            with self.assertRaises(ValueError) as caught:
                encode_utf8(text)
            self.assertIsNone(caught.exception.__context__)
        for ids in ((-1,), (256,), (True,), (1.0,), ("1",), (0xFF,), (0xC0, 0x80), (0xC3,)):
            with self.subTest(ids=ids):
                with self.assertRaises(ValueError) as caught:
                    decode_utf8(ids)
                self.assertIsNone(caught.exception.__context__)
        with self.assertRaises(TypeError):
            encode_utf8(b"text")
        with self.assertRaises(TypeError):
            decode_utf8("text")

    def test_root_import_works_with_standard_library_only(self):
        package_parent = str(Path(tokenizer_engine.__file__).resolve().parents[1])
        environment = dict(os.environ, PYTHONPATH=package_parent)
        completed = subprocess.run(
            [sys.executable, "-S", "-c",
             "import sys; from tokenizer_engine import encode_utf8, decode_utf8; "
             "assert decode_utf8(encode_utf8('räka🐎').ids) == 'räka🐎'; "
             "assert 'torch' not in sys.modules; assert 'classification_engine' not in sys.modules"],
            env=environment, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)


if __name__ == "__main__":
    unittest.main()

