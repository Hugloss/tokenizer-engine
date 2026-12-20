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
         EXP / "test_verify.py", EXP / "test_separation.py")
EXPECTED = (5, 2, 1, 2, 2)
SOURCES = TESTS + (ROOT / "src/tokenizer_engine/__init__.py", ROOT / "src/tokenizer_engine/utf8.py", ROOT / "src/tokenizer_engine/char_evidence.py",
                   ROOT / "src/tokenizer_engine/sense_fusion.py",
                   ROOT / "src/tokenizer_engine/indexed_char_evidence.py",
                   EXP / "grouped_postings.py", EXP / "scoring_candidates.py",
                   EXP / "strategy_evidence.py", Path(__file__).resolve())


def valid_summary(stderr, expected):
    counts = re.findall(r"^Ran (\d+) tests? in ", stderr, re.MULTILINE)
    return counts == [str(expected)] and stderr.rstrip().endswith("\nOK")


# Execute each test in a fresh interpreter and check imported source paths
# in that same interpreter after unittest completes.
BOOTSTRAP = """
import runpy
import sys
from pathlib import Path
path = Path(sys.argv[1]).resolve()
root = Path(sys.argv[2]).resolve()
sys.argv = [str(path), "-v"]
sys.path.insert(0, str(path.parent))
try:
    runpy.run_path(str(path), run_name="__main__")
except SystemExit as exc:
    if exc.code != 0:
        raise
    required = {"tokenizer_engine", "tokenizer_engine.char_evidence",
                "tokenizer_engine.sense_fusion", "tokenizer_engine.indexed_char_evidence",
                "tokenizer_engine.utf8"}
    if path.name in ("test_grouped_postings.py", "test_independent_oracle.py"):
        required.add("grouped_postings")
    local = {"grouped_postings", "scoring_candidates", "strategy_evidence"}
    if path.name == "test_separation.py":
        required.update(local)
    if path.name != "test_verify.py" and not required <= sys.modules.keys():
        raise RuntimeError("required test modules were not imported")
    for name in ("tokenizer_engine", "tokenizer_engine.utf8", "tokenizer_engine.char_evidence",
                 "tokenizer_engine.sense_fusion",
                 "tokenizer_engine.indexed_char_evidence", *sorted(local)):
        if name in sys.modules:
            expected = (root / "experiments/indexed_char_evidence" / (name + ".py")
                        if name in local else
                        root / "src" / (name.replace(".", "/") +
                        ("/__init__.py" if name == "tokenizer_engine" else ".py")))
            actual = Path(sys.modules[name].__file__).resolve()
            if actual != expected.resolve():
                raise RuntimeError(f"unexpected module origin: {name}: {actual}")
    print("SOURCE_ORIGINS_OK")
else:
    raise RuntimeError("test did not exit through unittest")
"""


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
                result = subprocess.run([sys.executable, "-B", "-c", BOOTSTRAP, str(path), str(ROOT)],
                                        cwd=ROOT, env=env, capture_output=True,
                                        text=True, timeout=60)
                counts = re.findall(r"^Ran (\d+) tests? in ", result.stderr, re.MULTILINE)
                valid = (valid_summary(result.stderr, expected) and
                         result.stdout.splitlines().count("SOURCE_ORIGINS_OK") == 1)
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
