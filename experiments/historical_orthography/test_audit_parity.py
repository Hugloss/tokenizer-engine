import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class AuditParity(unittest.TestCase):
    def check_pair(self, train, test, reject):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.tsv",Path(d)/"b.tsv"
            a.write_text(train,encoding="utf-8")
            b.write_text(test,encoding="utf-8")
            results=[subprocess.run([sys.executable,str(Path(__file__).with_name(script)),str(a),str(b)],capture_output=True,text=True) for script in ("qualify.py","split_audit.py")]
            for r in results:
                self.assertEqual(r.returncode != 0,reject,r.stderr)
            audit=json.loads(results[1].stdout)
            self.assertEqual(audit["canonical_overlap"]["identical_row_multiset"],reject)
            if not reject:
                self.assertEqual(json.loads(results[0].stdout)["canonical_overlap"],audit["canonical_overlap"])
    def test_canonical(self):
        self.check_pair("ä\tå\n","a\u0308\ta\u030a\n",True)
    def test_historical_distinct(self):
        self.check_pair("aar\tår\n","år\tår\n",False)
    def test_case_distinct(self):
        self.check_pair("Å\tÅ\n","å\tå\n",False)
    def test_reordered(self):
        self.check_pair("a\tb\nc\td\n","c\td\na\tb\n",True)

if __name__=="__main__": unittest.main()
