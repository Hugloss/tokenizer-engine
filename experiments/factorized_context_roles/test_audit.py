import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from audit import audit,read_evidence,HERE

class AuditTests(unittest.TestCase):
    def test_receipt_reconstruction(self):
        r=audit()
        self.assertEqual(r["role_rows"],16632)
        self.assertEqual(r["pair_rows"],16128)

    def test_corrupted_archive(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ("MANIFEST_061.json",*json.loads((HERE/"MANIFEST_061.json").read_text())["files"]):
                (root/name).write_bytes((HERE/name).read_bytes())
            path=root/"receipt_061_seed0.json.xz"
            b=bytearray(path.read_bytes());b[-10]^=1;path.write_bytes(b)
            with self.assertRaisesRegex(ValueError,"packed digest"):read_evidence(root)

if __name__=="__main__":unittest.main()
