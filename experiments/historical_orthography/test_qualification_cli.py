import subprocess
import sys
import tempfile
import unittest
import json
from pathlib import Path

SCRIPT = Path(__file__).with_name("qualify.py")

class QualificationCLI(unittest.TestCase):
    def run_split(self, train, test):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"train.tsv",Path(d)/"test.tsv"
            a.write_text(train,encoding="utf-8")
            b.write_text(test,encoding="utf-8")
            return subprocess.run([sys.executable,str(SCRIPT),str(a),str(b)],
                                  capture_output=True,text=True)
    def test_reordered_rejected(self):
        r=self.run_split("lif\tliv\nvar\tvar\n","var\tvar\nlif\tliv\n")
        self.assertNotEqual(r.returncode,0)
        self.assertIn("identical train and test row multisets",r.stderr)
    def test_partial_overlap_reported(self):
        r=self.run_split("lif\tliv\nvar\tvar\n","lif\tliv\nbref\tbrev\n")
        self.assertEqual(r.returncode,0,r.stderr)
        result=json.loads(r.stdout)
        self.assertEqual(result["overlap"]["shared_pair_occurrences"],1)
        self.assertEqual(result["metrics"]["memorizer"]["all"]["correct"],1)

if __name__=="__main__": unittest.main()
