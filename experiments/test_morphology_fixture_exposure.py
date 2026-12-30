import base64
import gzip
import lzma
import unittest
from .morphology_fixture_exposure import fixture_exposure
from .test_morphology_exposure_audit import pins


class FixtureExposureTests(unittest.TestCase):
    def test_decoded_strings_and_archives(self):
        files = {"benchmarks/fiction.jsonl": '{"a":"fikt\\u00e5","b":"fikt\u2028loma"}\n'.encode(),
                 "experiments/fiction.json.xz.b64": base64.b64encode(lzma.compress(b'{"x":"lomar"}')),
                 "experiments/fiction.json.gz": gzip.compress(b'{"w":"fista"}'),
                 "tools/fiction.py": b'x="fikt\\u00f6"'}
        result = fixture_exposure(files=files, pins=pins(files), commit="a"*40, prior_words=("old",))
        self.assertTrue({"fiktå", "lomar", "fista", "fiktö", "loma", "old"} <= result.words)
        self.assertEqual(result.report()["counts"]["compressed_files"], 2)
        self.assertFalse(result.report()["complete_historical_exposure"])

    def test_reject_drift_and_malformed_archive(self):
        files = {"f.json.gz": b"not compressed"}
        with self.assertRaises(ValueError):
            fixture_exposure(files=files, pins=pins(files), commit="a"*40, prior_words=("old",))
        with self.assertRaises(ValueError):
            fixture_exposure(files=files, pins=pins({}), commit="a"*40, prior_words=("old",))
