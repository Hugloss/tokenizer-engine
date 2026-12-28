"""Offline v1 model admission and independent uv runtime identity for EXP008."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import importlib.metadata
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tomllib
from zipfile import ZipFile

_MODELS = {"saldo.compound.pickle", "stats.pickle", "nst_comp_pos.pickle"}
_NOTICE = "models-MIT.txt"
_LOCK = Path(__file__).resolve().parents[2] / "uv.lock"
_FIELDS = {"source_id", "index_commit", "index_register_path", "index_register_sha256",
           "intake_sha256", "model_commit", "data_acquisition_commit", "licence", "files"}
_FALSE = {"training_authorized", "bytes_in_git", "point_in_time_verified",
          "catalog_independently_attested", "rights_independently_authenticated"}


def _require(condition, reason="invalid teacher provenance"):
    if not condition:
        raise ValueError(reason)


def _hex(value, n=64):
    _require(isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{n}}}", value))
    return value


def _check(raw, expected):
    _require(sha256(raw).hexdigest() == _hex(expected), "teacher artifact digest mismatch")
    return raw


def _read(path, limit, *, allow_empty=False):
    _require(path.resolve() == path and path.is_file(), "missing or linked teacher file")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as f:
        info = os.fstat(f.fileno())
        _require(stat.S_ISREG(info.st_mode) and (allow_empty or info.st_size > 0) and info.st_size <= limit, "invalid file size")
        raw = f.read(info.st_size + 1)
        _require(len(raw) == info.st_size, "file size changed")
        return raw


def _unique(items):
    result = dict(items)
    _require(len(result) == len(items), "duplicate metadata field")
    return result


def _json(path, digest):
    obj = json.loads(_check(_read(path, 131072), digest), object_pairs_hook=_unique)
    _require(isinstance(obj, dict))
    return obj


def _locked_release():
    with _LOCK.open("rb") as stream:
        packages = tomllib.load(stream)["package"]
    package, = [p for p in packages if p["name"] == "sparv"]
    wheel, = package["wheels"]
    name = wheel["url"].rsplit("/", 1)[-1]
    _require(name == f"sparv-{package['version']}-py3-none-any.whl"
             and wheel["hash"].startswith("sha256:"), "unexpected uv release")
    return package["version"], name, _hex(wheel["hash"][7:])


def _identity(version, wheel_hash, hashes):
    _require("sparv/modules/saldo/compound.py" in hashes
             and f"sparv-{version}.dist-info/licenses/LICENSE" in hashes,
             "missing implementation or software notice")
    raw = json.dumps([version, wheel_hash, hashes], sort_keys=True, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()


def wheel_identity(raw):
    """Derive a separate runtime pin from an independently trusted, uv-locked wheel."""
    version, _, expected = _locked_release()
    hashes = {}
    with ZipFile(io.BytesIO(_check(raw, expected))) as wheel:
        for name in wheel.namelist():
            if name.startswith("sparv/") or name in _metadata_files(version):
                _require(name not in hashes)
                hashes[name] = sha256(wheel.read(name)).hexdigest()
    return _identity(version, expected, hashes)


def _metadata_files(version):
    return {f"sparv-{version}.dist-info/{f}" for f in ("licenses/LICENSE", "METADATA")}


def _runtime(runtime_sha256):
    version, _, wheel_hash = _locked_release()
    dist = importlib.metadata.distribution("sparv")
    _require(dist.version == version, "unexpected installed Sparv version")
    base = Path(dist.locate_file("")).resolve()
    root = base / "sparv"
    spec = importlib.util.find_spec("sparv")
    _require(spec is not None and spec.origin == str(root / "__init__.py"),
             "unexpected Sparv import location")
    names = _metadata_files(version)
    for path in root.rglob("*"):
        _require(not path.is_symlink(), "linked runtime path")
        if path.is_file() and "__pycache__" not in path.relative_to(root).parts:
            names.add(path.relative_to(base).as_posix())
    hashes = {name: sha256(_read(base / name, 32 << 20, allow_empty=True)).hexdigest() for name in names}
    _require(_identity(version, wheel_hash, hashes) == _hex(runtime_sha256),
             "installed Sparv payload mismatch")
    for name, module in tuple(sys.modules.items()):
        if name == "sparv" or name.startswith("sparv."):
            location = getattr(module, "__file__", None)
            _require(location and Path(location).is_relative_to(root)
                     and Path(location).relative_to(base).as_posix() in hashes,
                     "unexpected loaded Sparv module")
    return root / "modules/saldo/compound.py"


def _receipt(record, item):
    fields = _FALSE | {"schema_version", "record_type", "source_id", "source_url",
                       "original_filename", "bytes_verified", "sha256", "downloaded",
                       "operator_use_scope", "permission_evidence_ref", "acquired_at_utc"}
    _require(record.keys() == fields, "incomplete teacher receipt")
    _require(type(record["schema_version"]) is int and record["schema_version"] == 1
             and record["record_type"] == "CALLER_PINNED_STREAM_BYTES_ONLY"
             and record["source_id"] == "TOK-D014" and record["source_url"] == item["url"]
             and record["original_filename"] == item["name"]
             and type(record["bytes_verified"]) is int and record["bytes_verified"] == item["bytes"]
             and record["sha256"] == item["sha256"] and type(record["downloaded"]) is bool
             and all(record[k] is False for k in _FALSE), "teacher receipt mismatch")
    for field, limit in (("operator_use_scope", 256), ("permission_evidence_ref", 512)):
        text = record[field]
        _require(isinstance(text, str) and text.strip() and text.isprintable() and len(text) <= limit,
                 "missing receipt permission evidence")
    stamp = record["acquired_at_utc"]
    _require(isinstance(stamp, str) and stamp.endswith("+00:00"), "invalid acquisition clock")
    dt = datetime.fromisoformat(stamp)
    _require(dt.isoformat() == stamp and dt <= datetime.now(timezone.utc) + timedelta(minutes=5),
             "invalid acquisition clock")


def preflight(directory, manifest_sha256, runtime_sha256=None):
    """Return only the checked bytes. Trust must come from outside the bundle."""
    root = Path(directory).absolute()
    meta = _json(root / "provenance.json", manifest_sha256)
    legacy = "schema" not in meta
    names = _MODELS | {_NOTICE}
    fields = _FIELDS.copy()
    if legacy:
        _, wheel, wheel_hash = _locked_release()
        names.add(wheel)
    else:
        _require(meta["schema"] == "sparv-models-v1", "unknown teacher schema")
        fields.update(("schema", "parent_manifest_sha256", "publisher_commit"))
        _hex(meta.get("parent_manifest_sha256"))
        _hex(meta.get("publisher_commit"), 40)
        _hex(runtime_sha256)
        _require({p.name for p in root.iterdir()} ==
                 names | {n + ".receipt.json" for n in names} | {"provenance.json"},
                 "missing or extra bundle files")
    _require(meta.keys() == fields and meta["source_id"] == "TOK-D014"
             and meta["index_register_path"] == "collections/tokenization/README.md"
             and isinstance(meta["licence"], str) and meta["licence"].startswith("MIT")
             and isinstance(meta["files"], list))
    for k in ("index_commit", "model_commit", "data_acquisition_commit"):
        _hex(meta[k], 40)
    for k in ("intake_sha256", "index_register_sha256"):
        _hex(meta[k])
    rev = meta["model_commit"]
    checked = {}
    for item in meta["files"]:
        _require(isinstance(item, dict) and set(item) ==
                 {"name", "url", "receipt", "bytes", "sha256", "receipt_sha256"})
        name = item["name"]
        _require(isinstance(name, str) and name in names and name not in checked)
        if name in _MODELS:
            url = f"https://media.githubusercontent.com/media/spraakbanken/sparv-models/{rev}/saldo/{name}"
        elif name == _NOTICE:
            url = f"https://raw.githubusercontent.com/spraakbanken/sparv-models/{rev}/LICENSE"
        else:
            url = item["url"]
            _require(url.startswith("https://files.pythonhosted.org/") and url.endswith("/" + wheel)
                     and item["sha256"] == wheel_hash, "wheel differs from lock")
        _require(item["url"] == url and item["receipt"] == name + ".receipt.json"
                 and type(item["bytes"]) is int and 0 < item["bytes"] <= 512 << 20)
        _receipt(_json(root / item["receipt"], item["receipt_sha256"]), item)
        raw = _read(root / name, item["bytes"])
        _require(len(raw) == item["bytes"], "artifact length mismatch")
        checked[name] = _check(raw, item["sha256"])
    _require(checked.keys() == names, "incomplete teacher bundle")
    if legacy:
        derived = wheel_identity(checked[wheel])
        _require(runtime_sha256 in (None, derived), "runtime pin mismatch")
        runtime_sha256 = derived
    module = _runtime(runtime_sha256)
    return module, {n: checked[n] for n in _MODELS}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Compute a runtime digest from an approved uv wheel")
    parser.add_argument("wheel", type=Path)
    print(wheel_identity(_read(parser.parse_args().wheel.absolute(), 32 << 20)))
