"""G3 registry generator tests on fictional trees."""
import os
from pathlib import Path
import tempfile
import unittest

if __package__:
    from .benchmark_registry import family_for, gaps, render, scan
else:
    from benchmark_registry import family_for, gaps, render, scan


class RegistryTests(unittest.TestCase):
    def test_scanner_rejects_external_documents_and_output_links(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            docs = root / "docs"
            docs.mkdir(parents=True)
            (root / "experiments").mkdir()
            outside = Path(temp) / "outside.md"
            outside.write_text("EXP900", encoding="utf-8")
            for name in ("evidence.md", "BENCHMARK_REGISTRY.md"):
                link = docs / name
                link.symlink_to(outside)
                with self.assertRaisesRegex(ValueError, "symlinked"):
                    scan(str(root))
                link.unlink()
            docs.rmdir()
            docs.symlink_to(temp, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlinked"):
                scan(str(root))

    def test_non_exp_gaps_and_directory_collisions(self):
        self.assertEqual(gaps({"WORD002": set()}, "WORD"), ["WORD001"])
        text = render({"EXP008": {"reference.md"}},
                      collisions={"EXP008": ("experiments/a", "experiments/b")})
        self.assertIn("EXP008 — experiments/a, experiments/b", text)

    def test_family_mapping(self):
        self.assertEqual(family_for("EXP", 63)[0],
                         "COMPOUND gold/stress series")
        self.assertEqual(family_for("SEM", 4)[0], "SEMANTICS")
        self.assertEqual(family_for("EXP", 500)[0], "UNMAPPED")

    def test_gaps_and_fixture_exclusion(self):
        found = {"EXP004": set(), "EXP006": set(), "EXP999": set()}
        self.assertEqual(gaps(found),
                         ["EXP001", "EXP002", "EXP003", "EXP005"])

    def test_scan_and_render(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "experiments"))
            os.makedirs(os.path.join(root, "docs"))
            with open(os.path.join(root, "docs", "X.md"), "w") as handle:
                handle.write("EXP063 and EXP067 completed\n")
            found = scan(root)
            self.assertEqual(set(found), {"EXP063", "EXP067"})
            text = render(found)
            # EXP067 is no longer reserved/deferred after its gold run.
            self.assertNotIn("deferred by EXP063 amendment A4", text)
            self.assertIn("| EXP067 | COMPOUND gold/stress series | C1-C3 |", text)
            self.assertIn("CHUNK008/015/016", text)


if __name__ == "__main__":
    unittest.main()
