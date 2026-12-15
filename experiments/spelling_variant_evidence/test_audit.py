import copy
from hashlib import sha256
import json
import unittest

from audit import audit, HERE


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((HERE / "VERIFICATION_051.json").read_text(encoding="utf-8"))
        self.receipt = (HERE / "receipt_051.json").read_bytes()

    def test_exact_replay(self):
        audit()

    def test_receipt_mutation(self):
        with self.assertRaisesRegex(ValueError, "receipt digest mismatch"):
            audit(receipt=self.receipt + b" ")

    def test_matching_hash_cannot_allow_wrong_rows(self):
        wrong = json.loads(self.receipt)
        wrong["rows"][0]["arms"]["guarded"]["selected"] = "Örnar"
        corrupted = (json.dumps(wrong, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        manifest = copy.deepcopy(self.manifest)
        manifest["receipt_sha256"] = sha256(corrupted).hexdigest()
        with self.assertRaisesRegex(ValueError, "full row replay differs"):
            audit(manifest=manifest, receipt=corrupted)

    def test_source_digest_mutation(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["source_sha256"]["src/tokenizer_engine/spelling_variants.py"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source digest mismatch"):
            audit(manifest=manifest)

    def test_missing_source_pin(self):
        manifest = copy.deepcopy(self.manifest)
        del manifest["source_sha256"]["src/tokenizer_engine/spelling_variants.py"]
        with self.assertRaisesRegex(ValueError, "incomplete source manifest"):
            audit(manifest=manifest)
