"""G1 receipt format tests. Fictional receipts only."""
import copy
import sys
import unittest

if __package__:
    from .receipt import (ReceiptError, canonical_dumps, receipt_sha256,
                          recognize_legacy, validate_receipt)
else:
    from receipt import (ReceiptError, canonical_dumps, receipt_sha256,
                         recognize_legacy, validate_receipt)


def valid(**overrides):
    receipt = {
        "format": "tokenizer-experiment-receipt/1",
        "experiment": "EXP999",
        "status": "scored",
        "evidence_class": "synthetic",
        "promotion_eligible": False,
        "protocol": {"ref": "experiments/example/PROTOCOL.md",
                     "sha256": "a" * 64},
        "code": {"commit": "abc1234", "python": "3.12.3"},
        "budget": {"cores": 2, "threads": 2},
        "arms": {"A0": {"exact": 0.5}, "A1": {"exact": 0.4}},
        "guard_metrics": {"simplex_false_split_increase_pp": 0.2},
        "created_utc": "2026-12-22T20:00:00Z",
    }
    receipt.update(overrides)
    return receipt


class ReceiptTests(unittest.TestCase):
    def test_metadata_and_json_values_are_checked_before_hashing(self):
        for key, value in (("created_utc", "Z"), ("created_utc", "2026-02-31T12:00:00Z"),
                           ("status", []), ("evidence_class", {}),
                           ("arms", {"A0": None}), ("seeds", [float("nan")]),
                           ("notes", {1: "not a JSON key"})):
            with self.subTest(key=key), self.assertRaisesRegex(ReceiptError, key):
                validate_receipt(valid(**{key: value}))
        with self.assertRaisesRegex(ReceiptError, "notes"):
            validate_receipt(valid(guard_metrics={}))
        validate_receipt(valid(guard_metrics={}, notes="blocked before scoring"))
        self.assertIsNone(recognize_legacy({"format": []}))
        self.assertEqual(recognize_legacy({"format": "EXP063-mock-v3"}), "EXP063-mock-v3")
        self.assertEqual(recognize_legacy({"format": "EXP063-mock-v4"}), "EXP063-mock-v4")

    def test_validate_rejects_nonserializable_values_with_paths(self):
        receipt = valid()
        receipt["notes"] = [receipt]
        with self.assertRaisesRegex(ReceiptError, r"\$\.notes\[0\]"):
            validate_receipt(receipt)
        limit = sys.get_int_max_str_digits()
        if limit:
            with self.assertRaisesRegex(ReceiptError, r"\$\.seeds\[0\]"):
                validate_receipt(valid(seeds=[10 ** limit]))
        # A shared object without a cycle is valid JSON.
        shared = {"score": 1}
        canonical_dumps(valid(arms={"A0": shared, "A1": shared}))

    def test_valid_receipt_and_canonical_hash(self):
        receipt = valid()
        self.assertIs(validate_receipt(receipt), receipt)
        self.assertEqual(receipt_sha256(receipt),
                         receipt_sha256(copy.deepcopy(receipt)))
        self.assertIn('"experiment":"EXP999"', canonical_dumps(receipt))

    def test_synthetic_cannot_promote(self):
        with self.assertRaisesRegex(ReceiptError, "promotion_eligible"):
            validate_receipt(valid(promotion_eligible=True))

    def test_negative_and_blocked_are_first_class(self):
        for status in ("negative_result", "blocked",
                       "underpowered_not_scored", "failed"):
            validate_receipt(valid(status=status))
        with self.assertRaises(ReceiptError):
            validate_receipt(valid(status="blocked",
                                   promotion_eligible=True,
                                   evidence_class="gold",
                                   data={"source_id": "TOK-D001",
                                         "sha256": "b" * 64}))

    def test_gold_requires_source_and_hash(self):
        with self.assertRaisesRegex(ReceiptError, r"\$\.data"):
            validate_receipt(valid(evidence_class="gold"))
        validate_receipt(valid(
            evidence_class="gold", promotion_eligible=True,
            data={"source_id": "TOK-D001", "sha256": "b" * 64}))

    def test_missing_and_malformed_fields_name_path(self):
        receipt = valid()
        del receipt["arms"]
        with self.assertRaisesRegex(ReceiptError, "arms"):
            validate_receipt(receipt)
        with self.assertRaisesRegex(ReceiptError, r"\$\.budget\.cores"):
            validate_receipt(valid(budget={"cores": 0, "threads": 2}))
        with self.assertRaisesRegex(ReceiptError, r"\$\.code\.commit"):
            validate_receipt(valid(code={"commit": "main",
                                         "python": "3.12.3"}))

    def test_legacy_receipts_recognized_not_rewritten(self):
        self.assertEqual(recognize_legacy({"format": "EXP063-mock-v2"}),
                         "EXP063-mock-v2")
        self.assertIsNone(recognize_legacy(valid()))
        with self.assertRaises(ReceiptError):
            validate_receipt({"format": "EXP063-mock-v2"})


if __name__ == "__main__":
    unittest.main()
