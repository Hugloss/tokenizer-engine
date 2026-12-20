import gzip
from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import patch

from vector_ingestion import extract


class VectorIngestionTests(unittest.TestCase):
    data = b"2 2\na 1 0\nb 1 0\n"

    def read(self, data, *, path="test.vec", expected=None, words=("a", "b")):
        digest = sha256(data if expected is None else expected).hexdigest()
        with patch("vector_ingestion.open", return_value=BytesIO(data)):
            return extract(path, words, expected_sha256=digest, dimensions=2)

    def test_no_second_pass_on_mutable_original(self):
        class ChangingFile(BytesIO):
            def seek(self, offset, whence=0):
                super().seek(0)
                self.write(b"2 2\na 1 0\nb 0 1\n")
                return super().seek(offset, whence)

        with patch("vector_ingestion.open", return_value=ChangingFile(self.data)) as opened:
            vectors, receipt = extract("fixture.vec", ["a", "b"], dimensions=2,
                                       expected_sha256=sha256(self.data).hexdigest())
        opened.assert_called_once()
        self.assertEqual(vectors.compare("a", "b"), (1., 1.))
        self.assertEqual(receipt["sha256"], sha256(self.data).hexdigest())

    def test_digest_covers_unselected_rows(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.read(self.data, expected=self.data.replace(b"b 1 0", b"b 0 1"), words=("a",))

    def test_compressed_identity_and_truncation(self):
        raw = gzip.compress(self.data, mtime=0)
        _, receipt = self.read(raw, path="test.vec.gz")
        self.assertEqual(receipt["sha256"], sha256(raw).hexdigest())
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.read(raw, path="test.vec.gz", expected=self.data)
        with self.assertRaises(EOFError):
            self.read(raw[:-2], path="test.vec.gz")

    def test_truncated_row_count(self):
        with self.assertRaisesRegex(ValueError, "row count"):
            self.read(b"2 2\na 1 0\n")

    def test_normalized_collision(self):
        with self.assertRaisesRegex(ValueError, "collision"):
            self.read("2 2\nÄ 1 0\na\u0308 0 1\n".encode(), words=("ä",))
