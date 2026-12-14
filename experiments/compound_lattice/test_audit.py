"""Independent EXP008 frozen-receipt negative-control checks."""

import copy
import json
import lzma
from pathlib import Path
import tempfile
import unittest
from audit import ROOT, audit, verify_document


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads(lzma.decompress((ROOT/'receipt_008.json.xz').read_bytes()))

    def test_complete_reconciliation(self):
        s=audit()
        self.assertEqual(s['dp_s_edit']['test']['exact'],93)
        self.assertEqual(s['dp_exact']['test']['exact'],47)
        self.assertEqual(s['dp_s']['test']['exact'],87)

    def test_archive_byte_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            path=Path(dirname)/'receipt_008.json.xz'
            raw=bytearray((ROOT/'receipt_008.json.xz').read_bytes())
            raw[-1]^=1
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError,'compressed evidence digest'):
                audit(path)

    def test_missing_and_duplicate_predictions_rejected(self):
        for mutation in ('missing','duplicate'):
            doc=copy.deepcopy(self.doc)
            if mutation=='missing':doc['per_row'].pop()
            else:doc['per_row'].append(doc['per_row'][0])
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,'duplicate|incomplete'):
                verify_document(doc)

    def test_false_golds_and_f1_forgery_rejected(self):
        d=copy.deepcopy(self.doc)
        d['per_row'][0]['gold_cuts']=[-1]
        with self.assertRaisesRegex(ValueError,'gold annotation'):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d['results']['dp_s_edit']['metrics']['test']['f1']=0.01
        with self.assertRaisesRegex(ValueError,'F1 or rate'):
            verify_document(d)

    def test_source_and_utf8_provenance_rejected(self):
        d=copy.deepcopy(self.doc)
        d['source_sha256']['src/tokenizer_engine/compounds.py']='0'*64
        with self.assertRaisesRegex(ValueError,'source'):
            verify_document(d)
        d=copy.deepcopy(self.doc)
        d['per_row'][0]['round_trip']=False
        with self.assertRaisesRegex(ValueError,'reconstruction'):
            verify_document(d)


if __name__=='__main__':unittest.main()
