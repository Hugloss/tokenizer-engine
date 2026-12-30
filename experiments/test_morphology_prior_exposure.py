"""Fictional authorization/shape tests; authentic sources remain private."""
from hashlib import sha256
import json
import unittest

from .morphology_prior_exposure import SCOPE, _original, _csv_words, _swewic_words


class HistoricalReplayTests(unittest.TestCase):
    def test_receipt_requires_original_scope_and_bytes(self):
        raw = b"fiction"
        receipt = {"schema_version": 1, "record_type": "CALLER_PINNED_BYTES_ONLY",
                   "source_id": "TOK-D001", "original_filename": "fiction.csv",
                   "operator_use_scope": SCOPE, "permission_evidence_ref": "fictional approval",
                   "bytes_verified": len(raw), "sha256": sha256(raw).hexdigest(),
                   **{k: False for k in ("bytes_in_git", "training_authorized",
                         "rights_independently_authenticated", "catalog_independently_attested",
                         "point_in_time_verified")}}
        def check(data, value):
            pin = json.dumps(value).encode()
            return _original(data, pin, sha256(pin).hexdigest(), source_id="TOK-D001", filename="fiction.csv")
        self.assertEqual(check(raw, receipt)["bytes"], len(raw))
        for bad in (dict(receipt, training_authorized=True), dict(receipt, schema_version=True),
                    dict(receipt, operator_use_scope="EXP063 evaluation only"),
                    dict(receipt, original_filename="wrong.csv")):
            with self.assertRaises(ValueError):
                check(raw, bad)
        with self.assertRaises(ValueError):
            check(b"bad", receipt)

    def test_select_lexical_fields_only_and_reject_bad_csv(self):
        data = b"Word,Feature,Examples\nfikta,N,fikta|loma\nlomar,V,loma\n"
        self.assertEqual(_csv_words(data, fields=("Word", "Examples"), expected_rows=2),
                         {"fikta", "loma", "lomar"})
        for bad in (b"Word,Word,Examples\nfikta,N,loma\n", b"Word,Examples\nfikta\n"):
            with self.assertRaises(ValueError):
                _csv_words(bad, fields=("Word", "Examples"), expected_rows=1)
        with self.assertRaises(ValueError):
            _swewic_words(b"fiction")
