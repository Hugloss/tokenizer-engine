"""Exact-blob and no-reassignment controls; no real source words."""
from hashlib import sha1
import unittest
from .morphology_exposure_audit import authored_exposure, narrow_proposed_partition
from .morphology_partition import propose_family_partition
from .test_morphology_source_cases import original


def pins(files):
    return {path:(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),len(raw))
            for path,raw in files.items()}


class ExposureAuditTests(unittest.TestCase):
    def test_exact_bytes_and_decoded_literals_comments_docs(self):
        files={"tests/test_fiction.py": b'# fikta\nx = "fikt\\u00e5"\n',
               "docs/fiction.md": "LOMA".encode()}
        result=authored_exposure(files=files,pins=pins(files),commit="a"*40,prior_words=("old",))
        self.assertTrue({"fikta","fiktå","loma","old"}.issubset(result.words))
        self.assertNotIn("fikta",repr(result))
        self.assertEqual(result.report()["counts"]["py"],1)
        self.assertFalse(result.report()["complete_historical_exposure"])
        with self.assertRaises(ValueError):
            authored_exposure(files={**files,"docs/fiction.md":b"drift"},pins=pins(files),
                              commit="a"*40,prior_words=("old",))
        with self.assertRaises(ValueError):
            authored_exposure(files={},pins=pins(files),commit="a"*40,prior_words=("old",))
 
    def test_narrow_can_only_exclude_original_arm(self):
        inf=original([("fikt","fikter","N;NOM;PL;INDF"),("loma","lomar","V;IND;SG;ACT;PRS")])
        der=original([("fikt","fiktig","N","ADJ","ig","suffix")])
        part=propose_family_partition(inflections=inf,derivations=der,supplemental=None,
                                     exposure_words=("unused",),seed=1,heldout_percent=20)
        files={"tests/test_fiction.py":b'x="fiktig"'}
        audit=authored_exposure(files=files,pins=pins(files),commit="a"*40,prior_words=("unused",))
        new,report=narrow_proposed_partition(part,inflections=inf,derivations=der,audit=audit)
        self.assertEqual(new.partition_of("fikt"),"excluded")
        self.assertEqual(new.partition_of("loma"),part.partition_of("loma"))
        self.assertFalse(report["heldout_verified"])
