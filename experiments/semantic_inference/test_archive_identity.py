import hashlib
import io
import unittest
from archive_identity import verify_archive


class ArchiveTests(unittest.TestCase):
    def test_exact(self):
        data = b"abc" * 50000
        self.assertEqual(verify_archive(io.BytesIO(data), hashlib.sha256(data).hexdigest(), len(data)), data)

    def test_invalid_content(self):
        digest = hashlib.sha256(b"abc").hexdigest()
        for data in (b"", b"ab", b"abd", b"abcd"):
            with self.assertRaises(ValueError):
                verify_archive(io.BytesIO(data), digest, 3)

    def test_invalid_metadata(self):
        digest = hashlib.sha256(b"abc").hexdigest()
        for d, n, budget in ((digest.upper(),3,3),(digest,0,3),(digest,3,2),(digest,True,3),(digest,3,True)):
            with self.assertRaises(ValueError):
                verify_archive(io.BytesIO(b"abc"), d, n, max_bytes=budget)

    def test_short_reads(self):
        class Short(io.BytesIO):
            def read(self, n):
                return super().read(min(n, 1))
        self.assertEqual(verify_archive(Short(b"abc"), hashlib.sha256(b"abc").hexdigest(), 3), b"abc")

    def test_read_budget(self):
        class Short(io.BytesIO):
            calls = 0
            def read(self, n):
                self.calls += 1
                return super().read(min(n, 1))
        data = b"abc"
        digest = hashlib.sha256(data).hexdigest()
        stream = Short(data)
        with self.assertRaisesRegex(ValueError, "read budget"):
            verify_archive(stream, digest, 3, max_reads=3)
        self.assertEqual(stream.calls, 2)
        stream = Short(data)
        self.assertEqual(verify_archive(stream, digest, 3, max_reads=4), data)
        self.assertEqual(stream.calls, 4)
        for budget in (True, 0, 1, 2.5):
            stream = Short(data)
            with self.assertRaises(ValueError):
                verify_archive(stream, digest, 3, max_reads=budget)
            self.assertEqual(stream.calls, 0)
