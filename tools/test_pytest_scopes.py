"""Offline cross-directory collection and execution controls."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from research_ledger import EMBEDDED_TESTS


ROOT = Path(__file__).resolve().parents[1]


class PytestScopeTests(unittest.TestCase):
    def invoke(self, root, *paths):
        env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONPATH=str(root))
        env.pop("PYTEST_ADDOPTS", None)
        result = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "--color=no", *paths],
            cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=60, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotRegex(result.stdout, r"\b[1-9]\d* skipped\b")
        return result.stdout

    def test_colliding_helpers_at_collection_and_inside_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("pyproject.toml", "conftest.py", "tools/study_paths.py",
                         "tools/research_ledger.py", "tools/pytest_replay.py",
                         "tools/verify_experiments.py", "tools/frozen_replay.py"):
                (root / name).parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            for parent in ("experiments/alpha", "experiments/beta", "benchmarks/gamma"):
                path = root / parent
                path.mkdir(parents=True)
                (path / "fixture.py").write_text(f"identity = {parent!r}\n")
                (path / "late.py").write_text(f"identity = {parent!r}\n")
                (path / "test_audit.py").write_text(
                    "import fixture\ndef test_local():\n"
                    "    import fixture as inside, late\n"
                    f"    assert fixture is inside and inside.identity == late.identity == {parent!r}\n")
            output = self.invoke(root, "experiments", "benchmarks")
            self.assertIn("3 passed", output)

    def test_replay_selection_runs_exact_method_and_propagates_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("pyproject.toml", "conftest.py", "tools/study_paths.py",
                         "tools/research_ledger.py", "tools/pytest_replay.py",
                         "tools/verify_experiments.py", "tools/frozen_replay.py",
                         "tools/study_unittest.py"):
                (root / name).parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(ROOT / name, root / name)
            folder = root / "experiments/automatic_context_roles"
            folder.mkdir(parents=True)
            test = folder / "test_audit.py"
            test.write_text(
                "import unittest, os\nclass Check(unittest.TestCase):\n"
                " def test_one(self): self.assertEqual(len(os.sched_getaffinity(0)), 2)\n"
                " def test_two(self): self.fail('selected failure')\n")
            args = (f"--checkpoint-python={sys.executable}",)
            self.assertIn("1 passed", self.invoke(root, *args, f"{test}::Check::test_one"))
            with self.assertRaisesRegex(AssertionError, "selected failure"):
                self.invoke(root, *args, f"{test}::Check::test_two")

    def test_dependency_paths_in_separate_pytest_processes(self):
        for name in ("compiled_byte_matching", "finite_state_byte_dp", "root_connectivity"):
            with self.subTest(study=name):
                output = self.invoke(ROOT, f"experiments/{name}")
                self.assertRegex(output, r"\b[1-9]\d* passed")

    def test_collection_includes_embedded_and_relative_tests(self):
        output = self.invoke(ROOT, "--collect-only", "experiments/compact_context",
                             "experiments/cross_layer_noisy_recovery")
        self.assertIn("compact_context/audit.py::", output)
        self.assertIn("cross_layer_noisy_recovery/test_baseline_receipt.py::", output)

    def test_collection_covers_all_suite_files(self):
        scopes = ("tests", "tools", "benchmarks", "experiments")
        expected = {p.relative_to(ROOT).as_posix()
                    for scope in scopes for pattern in ("test_*.py", "*_test.py")
                    for p in (ROOT / scope).rglob(pattern)}
        expected.update(f"experiments/{study}/{name}"
                        for study, names in EMBEDDED_TESTS.items() for name in names)
        output = self.invoke(ROOT, "--collect-only", *scopes)
        nodes = [line for line in output.splitlines() if "::" in line
                 and line.startswith(tuple(s + "/" for s in scopes))]
        self.assertEqual(len(nodes), len(set(nodes)), "duplicate test IDs")
        self.assertEqual({line.split("::", 1)[0] for line in nodes}, expected)
