"""Check archived evidence integrity and tamper rejection."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from audit import audit,read_evidence,HERE

class AuditTests(unittest.TestCase):
    def test_receipt_reconstruction(self):
        self.assertEqual(audit()["role_rows"],3744)

    def test_corrupted_archive(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ("MANIFEST_060.json",*json.loads((HERE/"MANIFEST_060.json").read_text())["files"]):
                (root/name).write_bytes((HERE/name).read_bytes())
            path=root/"receipt_060_seed0.json.gz"
            b=bytearray(path.read_bytes());b[-10]^=1;path.write_bytes(b)
            with self.assertRaisesRegex(ValueError,"packed digest"):read_evidence(root)

if __name__=="__main__":unittest.main()
