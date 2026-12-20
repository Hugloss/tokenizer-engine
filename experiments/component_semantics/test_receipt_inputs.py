"""Offline input checks use miniature byte fixtures, never replacement fits."""

from hashlib import sha256
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from receipt_inputs import receipt_pins, unpack_verified


class ReceiptInputTests(unittest.TestCase):
    def test_committed_index_has_one_pin_per_run(self):
        _, pins = receipt_pins()
        self.assertEqual(len(pins), 32)

    def test_archive_requires_exact_bytes_and_complete_unique_members(self):
        data = b'fixture'
        pins = {'a.json': sha256(data).hexdigest()}
        for names, content, wrong_hash, error in (
            (['a.json'], data, False, None),
            (['a.json'], data, True, 'archive SHA-256'),
            (['a.json'], b'changed', False, 'receipt SHA-256'),
            ([], data, False, 'incomplete'),
            (['a.json', 'a.json'], data, False, 'duplicate'),
            (['other.json'], data, False, 'unexpected'),
            (['../a.json'], data, False, 'unsafe'),
        ):
            with self.subTest(names=names, error=error), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                archive = folder / 'fixture.tar.xz'
                with tarfile.open(archive, 'w:xz') as tar:
                    for name in names:
                        member = tarfile.TarInfo(name)
                        member.size = len(content)
                        tar.addfile(member, io.BytesIO(content))
                digest = '0' * 64 if wrong_hash else sha256(archive.read_bytes()).hexdigest()
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        unpack_verified(archive, folder, digest, pins)
                else:
                    unpack_verified(archive, folder, digest, pins)
                    self.assertEqual((folder / 'a.json').read_bytes(), data)
                    with self.assertRaises(FileExistsError):
                        unpack_verified(archive, folder, digest, pins)
