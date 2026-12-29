"""Standalone authored receipt controls. No publisher data or model calls."""
from copy import deepcopy
import json
import unittest

from tokenizer_engine.sense_id_eval import SenseIdCase, SenseIdPrediction

if __package__:
    from .audit_sense_receipt import audit
    from .receipt import receipt_sha256
    from .sense_receipt import authored_receipt
else:
    from audit_sense_receipt import audit
    from receipt import receipt_sha256
    from sense_receipt import authored_receipt


def fixture(abstain=False):
    cases = [SenseIdCase("Banken, banken. Banken.", "banken", ("first", "other", "other")),
             SenseIdCase("Min stol.", "stol", ("third",))]
    answers = iter([(None, None)]*4 if abstain else [
        ("other", 0.6), ("other", 0.6), (None, None), ("third", 1)])
    return authored_receipt(
        cases, {"banken": ["first", "other"], "stol": ["third"]},
        lambda *_: SenseIdPrediction(*next(answers)), configuration={"fixture": 1},
        commit="abcdef0", created_utc="2026-12-29T00:00:00Z")


class SenseReceiptTests(unittest.TestCase):
    def test_roundtrip(self):
        for abstain in (False, True):
            receipt = fixture(abstain)
            raw = json.dumps(receipt)
            for value in ("banken", "stol", "first", "other", "third"):
                self.assertNotIn(value, raw.lower())
            audit(json.loads(raw), trusted_digest=receipt_sha256(receipt))
            metrics = receipt["arms"]["producer"]["metrics"]
            self.assertEqual(metrics["total"], 4)
            self.assertEqual(metrics["coverage"], 0 if abstain else 0.75)
            self.assertEqual(metrics["accuracy"], 0 if abstain else 0.5)
            if not abstain:
                self.assertEqual(metrics["curve"][-1]["coverage"], 0.75)
                self.assertEqual(metrics["pairs"]["correct"], 0)

    def test_boolean_id_does_not_authorize_integer_zero(self):
        receipt = fixture()
        surface = receipt["arms"]["producer"]["rows"][0]["surface"]
        receipt["data"]["inventory"][surface][0] = False
        with self.assertRaises(ValueError):
            audit(receipt, trusted_digest=receipt_sha256(receipt))

    def test_duplicate_span_rejected_before_first_prediction(self):
        cases = [SenseIdCase("Min stol.", surface, ("chair",))
                 for surface in ("stol", "Stol")]
        with self.assertRaisesRegex(ValueError, "repeated occurrence"):
            authored_receipt(cases, {c.surface: ["chair"] for c in cases},
                             lambda *_: self.fail("predictor called before admission"),
                             configuration={}, commit="abcdef0",
                             created_utc="2026-12-29T00:00:00Z")

    def test_tampering(self):
        receipt = fixture()
        with self.assertRaises(ValueError):
            audit(receipt, trusted_digest="0"*64)
        for change in (
                lambda a: a["metrics"].update(coverage=1.0),
                lambda a: a["metrics"]["curve"][0].update(covered=4),
                lambda a: a["metrics"]["pairs"].update(correct=1),
                lambda a: a["rows"][1].update(span=a["rows"][0]["span"]),
                lambda a: a["rows"][2].update(prediction=100),
                lambda a: a["rows"][0].update(prediction=0),
                lambda a: a["rows"].pop()):
            altered = deepcopy(receipt)
            change(altered["arms"]["producer"])
            with self.assertRaises(ValueError):
                audit(altered, trusted_digest=receipt_sha256(altered))
