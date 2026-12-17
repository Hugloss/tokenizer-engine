"""Run focused tests from the checkout; no hosted CI or timing claims."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments/indexed_char_evidence"
TESTS = (ROOT / "tests/test_indexed_char_evidence.py",
         EXP / "test_grouped_postings.py", EXP / "test_independent_oracle.py",
         EXP / "test_verify.py")
EXPECTED = (5, 2, 1, 2)
SOURCES = TESTS + (ROOT / "src/tokenizer_engine/__init__.py", ROOT / "src/tokenizer_engine/char_evidence.py",
                   ROOT / "src/tokenizer_engine/sense_fusion.py",
                   ROOT / "src/tokenizer_engine/indexed_char_evidence.py",
                   EXP / "grouped_postings.py", Path(__file__).resolve())


def valid_summary(stderr, expected):
    counts = re.findall(r"^Ran (\d+) tests? in ", stderr, re.MULTILINE)
    return counts == [str(expected)] and stderr.rstrip().endswith("\nOK")


def main():
    cores = sorted(os.sched_getaffinity(0))[:2]
    if len(cores) != 2:
        raise RuntimeError("two cores required")
    os.sched_setaffinity(0, cores)
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in SOURCES}
    rows = []
    for seed in ("0", "123"):
        for path, expected in zip(TESTS, EXPECTED, strict=True):
            env = dict(os.environ, PYTHONHASHSEED=seed,
                       PYTHONPATH=os.pathsep.join(map(str, (ROOT / "src", EXP))))
            try:
                result = subprocess.run([sys.executable, str(path), "-v"],
                                        cwd=ROOT, env=env, capture_output=True,
                                        text=True, timeout=60)
                counts = re.findall(r"^Ran (\d+) tests? in ", result.stderr, re.MULTILINE)
                valid = valid_summary(result.stderr, expected)
                rows.append(dict(seed=seed, test=str(path.relative_to(ROOT)),
                                 expected=expected, counts=counts, valid=valid,
                                 returncode=result.returncode, stdout=result.stdout,
                                 stderr=result.stderr))
            except subprocess.TimeoutExpired:
                rows.append(dict(seed=seed, test=str(path.relative_to(ROOT)),
                                 returncode=None, error="timeout"))
    unchanged = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest
                    for p, digest in hashes.items())
    passed = unchanged and len(rows) == 2 * len(TESTS) and all(r["returncode"] == 0 and r.get("valid", False) for r in rows)
    print(json.dumps(dict(cores=cores, python=sys.version, source_sha256=hashes,
                          unchanged=unchanged, runs=rows, passed=passed), indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
