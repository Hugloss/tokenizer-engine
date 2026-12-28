"""No teacher dependency, publisher files or network required."""
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import sparv_guard as guard
from sparv_teacher import load_sparv


def digest(b):
    return sha256(b).hexdigest()


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.bundle = base / "bundle"
        self.bundle.mkdir()
        self.site = base / "site"
        self.version = "5.3.1"
        self.wheel = "sparv-5.3.1-py3-none-any.whl"
        self.module = self.site / "sparv/modules/saldo/compound.py"
        b = io.BytesIO()
        with ZipFile(b, "w") as archive:
            for name in sorted(guard._metadata_files(self.version) | {
                    "sparv/__init__.py", "sparv/modules/saldo/compound.py", "sparv/py.typed"}):
                p = self.site / name
                p.parent.mkdir(parents=True, exist_ok=True)
                payload = b"" if name.endswith("typed") else b"# fictional"
                p.write_bytes(payload)
                archive.writestr(name, payload)
        self.wheel_bytes = b.getvalue()
        self.dist = SimpleNamespace(version=self.version, locate_file=lambda name: self.site)
        for method, result in [
            ("_locked_release", (self.version, self.wheel, digest(self.wheel_bytes))),
            ("importlib.metadata.distribution", self.dist),
            ("importlib.util.find_spec", SimpleNamespace(origin=str(self.site / "sparv/__init__.py"))),
        ]:
            self.enterContext(patch("sparv_guard." + method, return_value=result))
        self.runtime = guard.wheel_identity(self.wheel_bytes)
        rev = "a"*40
        self.meta = dict(schema="sparv-models-v1", source_id="TOK-D014", licence="MIT fixture",
                         parent_manifest_sha256="b"*64, publisher_commit="c"*40,
                         index_register_path="collections/tokenization/README.md",
                         index_commit="d"*40, index_register_sha256="e"*64, intake_sha256="f"*64,
                         data_acquisition_commit="1"*40, model_commit=rev, files=[])
        for name in ["models-MIT.txt", "saldo.compound.pickle", "stats.pickle", "nst_comp_pos.pickle"]:
            url = (f"https://raw.githubusercontent.com/spraakbanken/sparv-models/{rev}/LICENSE"
                   if name.endswith(".txt") else
                   f"https://media.githubusercontent.com/media/spraakbanken/sparv-models/{rev}/saldo/{name}")
            self.add(name, url, b"opaque " + name.encode())

    def add(self, name, url, raw):
        (self.bundle / name).write_bytes(raw)
        receipt = dict.fromkeys(guard._FALSE, False)
        receipt.update(schema_version=1, record_type="CALLER_PINNED_STREAM_BYTES_ONLY",
                       source_id="TOK-D014", source_url=url, original_filename=name,
                       bytes_verified=len(raw), sha256=digest(raw), downloaded=True,
                       operator_use_scope="test", permission_evidence_ref="fixture",
                       acquired_at_utc="2025-01-01T00:00:00+00:00")
        rn = name + ".receipt.json"
        data = json.dumps(receipt).encode()
        (self.bundle / rn).write_bytes(data)
        self.meta["files"].append(dict(name=name, url=url, bytes=len(raw), sha256=digest(raw),
                                       receipt=rn, receipt_sha256=digest(data)))

    def manifest(self):
        b = json.dumps(self.meta).encode()
        (self.bundle / "provenance.json").write_bytes(b)
        return digest(b)

    def rejected(self, msg):
        with patch("sparv_teacher._ModelReader") as reader:
            with self.assertRaisesRegex(ValueError, msg):
                load_sparv(self.bundle, manifest_sha256=self.manifest(), runtime_sha256=self.runtime)
            reader.assert_not_called()

    def legacy(self):
        for k in ("schema", "parent_manifest_sha256", "publisher_commit"):
            del self.meta[k]
        self.add(self.wheel, "https://files.pythonhosted.org/" + self.wheel, self.wheel_bytes)

    def test_verified_bytes_are_snapshots(self):
        module, checked = guard.preflight(self.bundle, self.manifest(), self.runtime)
        self.assertEqual(module, self.module)
        self.assertEqual(set(checked), guard._MODELS)
        (self.bundle / "stats.pickle").write_bytes(b"later")
        self.assertEqual(checked["stats.pickle"], b"opaque stats.pickle")

    def test_legacy_checks_wheel(self):
        self.legacy()
        _, checked = guard.preflight(self.bundle, self.manifest())
        self.assertEqual(set(checked), guard._MODELS)
        self.module.write_bytes(b"changed")
        self.rejected("payload mismatch")

    def test_changed_implementation_same_version(self):
        self.module.write_bytes(b"changed")
        self.rejected("payload mismatch")

    def test_version_and_location(self):
        self.dist.version = "0"
        self.rejected("version")
        self.dist.version = self.version
        self.dist.locate_file = lambda name: self.bundle
        self.rejected("location")

    def test_missing_last_file(self):
        (self.bundle / "nst_comp_pos.pickle").unlink()
        self.rejected("missing")

    def test_corrupted_final_bytes(self):
        (self.bundle / "nst_comp_pos.pickle").write_bytes(b"x"*len(b"opaque nst_comp_pos.pickle"))
        self.rejected("digest mismatch")

    def test_incomplete_receipt_with_matching_digest(self):
        last = self.meta["files"][-1]
        path = self.bundle / last["receipt"]
        values = json.loads(path.read_bytes())
        del values["acquired_at_utc"]
        path.write_text(json.dumps(values))
        last["receipt_sha256"] = digest(path.read_bytes())
        self.rejected("incomplete teacher receipt")

    def test_wrong_revision_and_missing_provenance(self):
        self.meta["model_commit"] = "9"*40
        self.rejected("provenance")
        del self.meta["index_commit"]
        self.rejected("provenance")

    def test_no_self_declared_runtime_or_unknown_format(self):
        self.runtime = None
        self.rejected("provenance")
        self.meta["schema"] = "next"
        self.rejected("unknown teacher schema")

    def test_bad_notice_and_missing_receipt(self):
        path = self.bundle / "models-MIT.txt"
        path.write_bytes(b"x" * path.stat().st_size)
        self.rejected("digest mismatch")
        (self.bundle / "nst_comp_pos.pickle.receipt.json").unlink()
        self.rejected("missing")

    def test_runtime_evidence_must_match_lock_and_installed_tree(self):
        with self.assertRaisesRegex(ValueError, "artifact digest mismatch"):
            guard.wheel_identity(self.wheel_bytes + b"changed")
        self.runtime = "0" * 64
        self.rejected("payload mismatch")
