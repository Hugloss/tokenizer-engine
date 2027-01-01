"""Only invented controls: no publisher sentences, labels or lexical units."""
import json
from hashlib import sha256
import unittest

from .swefn_sense_preflight import (
    Exposure, SWEFN_SCOPE, _marked, _member, align_frames, json_frames,
    record_key, tsv_frames, verify_receipt,
)


def exp(words=(), senses=(), records=()):
    return Exposure(frozenset(words), frozenset(senses), frozenset(records))


def frames():
    return (
        ("invented-a", ("zaviku..1",), ("[LU zaviku] [Agent qunep].",)),
        ("invented-b", ("zaviku..2",), ("[Agent wexaf] [LU zaviku].",)),
        ("invented-c", ("zaviku..3",), ()),
    )


class SwefnPreflightTests(unittest.TestCase):
    def run_frames(self, f=None, *, e=None, authored=()):
        f = frames() if f is None else f
        return align_frames(f, f, e if e is not None else exp(), authored_words=authored)

    def test_alignment_is_not_admission(self):
        r = self.run_frames()
        self.assertEqual(r["aligned_ambiguous"], 2)
        self.assertEqual(r["post_exposure_contrast_occurrences"], 2)
        self.assertEqual(r["post_exposure_contrast_senses"], 2)
        self.assertFalse(r["original_document_identity_available"])
        self.assertFalse(r["admitted"])
        self.assertFalse(r["scored"])

    def test_prior_non_gold_candidate_excludes_whole_surface(self):
        r = self.run_frames(e=exp(senses=["zaviku..3"]))
        self.assertEqual(r["dispositions"]["historical_inventory_sense"], 2)
        self.assertEqual(r["post_exposure_occurrences"], 0)

    def test_surface_and_record_exclusions(self):
        self.assertEqual(self.run_frames(authored={"zaviku"})[
            "post_exposure_occurrences"], 0)
        self.assertEqual(self.run_frames(e=exp(words=["zaviku"]))[
            "post_exposure_occurrences"], 0)
        r = self.run_frames(e=exp(records=[record_key("ZAVIKU  qunep.")]))
        self.assertEqual(r["dispositions"]["historical_exact_record"], 1)
        self.assertEqual(r["post_exposure_occurrences"], 1)
        self.assertEqual(r["post_exposure_contrast_occurrences"], 0)

    def test_markup_and_occurrence_fail_closed(self):
        self.assertEqual(_marked("[LU zaviku] [Agent qunep]."), (None, ("zaviku qunep.", "zaviku")))
        for invalid in ("[LU zaviku] zaviku.", "[LU zaviku] [LU:1 qunep].",
                        "[LU zaviku] [LU1 qunep].", "[LU:1 zaviku].",
                        "[LU zaviku [Role qunep]].", "[LU two words].",
                        "[Role zaviku].", "prefix[LU zaviku].",
                        "[LU zaviku] [Role qunep]. ]"):
            with self.subTest(invalid=invalid):
                self.assertIsNone(_marked(invalid)[1])

    def test_crossview_mismatch_fails_or_excludes(self):
        f = frames()
        with self.assertRaisesRegex(ValueError, "identity"):
            align_frames(f, f[:-1] + (("invented-c", ("zaviku..4",), ()),),
                         exp(), authored_words=())
        t = f[:1] + (("invented-b", ("zaviku..2",), ("[LU zaviku].",)),) + f[2:]
        r = align_frames(f, t, exp(), authored_words=())
        self.assertEqual(r["matched_examples"], 1)
        self.assertEqual(r["post_exposure_contrast_occurrences"], 0)

    def test_duplicates_and_nonunique_candidates(self):
        f = frames() + (("invented-d", ("zaviku..2",), frames()[0][2]),)
        r = self.run_frames(f)
        self.assertEqual(r["dispositions"]["duplicate_aligned_record"], 2)
        self.assertEqual(r["post_exposure_contrast_occurrences"], 0)
        # Repeated record even if the second frame has no eligible match.
        r = self.run_frames(frames() + (("invented-d", (), frames()[0][2]),))
        self.assertEqual(r["dispositions"]["duplicate_aligned_record"], 1)
        self.assertEqual(r["post_exposure_contrast_occurrences"], 0)
        # Frame with two sense IDs is not a uniquely derived occurrence label.
        f = frames()[1:] + (("invented-d", ("zaviku..1", "zaviku..2"), frames()[0][2]),)
        self.assertEqual(self.run_frames(f)["dispositions"]["no_unique_frame_lu"], 1)

    def test_views_parsed_without_source_data(self):
        j = b'[{"frame":"invented-a","LU":"zaviku..1","examples":"[LU zaviku]."}]'
        t = b'@invented-a\nLU\tzaviku..1\nexamples\n\t[LU zaviku].\n'
        self.assertEqual(json_frames(j), tsv_frames(t))
        with self.assertRaises(ValueError):
            json_frames(b'[{"frame":"a","frame":"b"}]')
        with self.assertRaises(ValueError):
            _member(b"invalid", "swefn-2-0.json.zip")

    def test_native_receipt_scope_and_pins(self):
        raw = b"authored-only"
        r = dict(schema_version=1, record_type="CALLER_PINNED_BYTES_ONLY",
                 source_id="TOK-D028", original_filename="fake.zip",
                 operator_use_scope=SWEFN_SCOPE, bytes_verified=len(raw),
                 sha256=sha256(raw).hexdigest(), permission_evidence_ref="authored")
        r.update({k: False for k in (
            "bytes_in_git", "training_authorized", "rights_independently_authenticated",
            "catalog_independently_attested", "point_in_time_verified")})
        def validate(data):
            receipt = json.dumps(data).encode()
            verify_receipt(raw, receipt, sha256(receipt).hexdigest(),
                           source="TOK-D028", filename="fake.zip", scope=SWEFN_SCOPE)
        validate(r)
        for key, value in (("operator_use_scope", "training"),
                           ("training_authorized", True), ("bytes_verified", False),
                           ("sha256", "0"*64), ("permission_evidence_ref", "")):
            with self.assertRaises(ValueError):
                validate(dict(r, **{key: value}))


if __name__ == "__main__":
    unittest.main()
