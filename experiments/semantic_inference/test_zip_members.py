import io
import unittest
import warnings
from zipfile import ZipFile, ZIP_DEFLATED
from zip_members import read_members


def fixture(entries):
    stream = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
            for name, data in entries:
                archive.writestr(name, data)
    return stream.getvalue()


class ZipMemberTests(unittest.TestCase):
    def test_selected(self):
        data = fixture([("train", b"a"*100), ("test", b"b"*1000)])
        self.assertEqual(read_members(data, ("train",), max_total_bytes=100), {"train": b"a"*100})

    def test_budget(self):
        data = fixture([("train", b"a"*100), ("dev", b"b"*100)])
        with self.assertRaises(ValueError):
            read_members(data, ("train","dev"), max_total_bytes=199)
        self.assertEqual(len(read_members(data, ("train","dev"), max_total_bytes=200)), 2)

    def test_duplicate(self):
        data = fixture([("train", b"a"), ("train", b"b")])
        with self.assertRaises(ValueError):
            read_members(data, ("train",), max_total_bytes=10)

    def test_missing_and_directory(self):
        data = fixture([("dir/", b""), ("train", b"a")])
        for names in (("missing",), ("dir/",), ("train","train"), ()):
            with self.assertRaises(ValueError):
                read_members(data, names, max_total_bytes=10)
