import unittest
from dataclasses import fields
from .inputs import inference_input

class InferenceInputTests(unittest.TestCase):
    def test_annotations_do_not_change_input(self):
        row = {"text": "Vi säljer cyklar.", "mention": "cykelbutik",
               "components": ["cykel", "butik"], "label": "sales"}
        changed = dict(row, mention="cykelverkstad", components=["other"],
                       label="repair", split="holdout", family="other")
        self.assertEqual(inference_input(row), inference_input(changed))
        self.assertEqual([f.name for f in fields(inference_input(row))], ["text"])

    def test_original_unicode(self):
        text = "  O\u0308rnar — W3xthuset  "
        self.assertEqual(inference_input({"text": text}).text.encode("utf-8"),
                         text.encode("utf-8"))

    def test_invalid_input(self):
        for text in ("", " ", None, 123):
            with self.assertRaises(ValueError):
                inference_input({"text": text})
