"""Keep legacy bare research imports local to the directory that owns them."""
from contextlib import contextmanager
from pathlib import Path
import sys
from importlib.util import find_spec

import pytest

from tools.study_paths import DEPENDENCIES

pytest_plugins = ("tools.pytest_replay",)

ROOT = Path(__file__).resolve().parent
_CACHE = pytest.StashKey[dict]()
_SCOPES = {"benchmarks", "experiments", "tools"}


@contextmanager
def study_imports(node):
    directory = node.path.parent
    if not directory.is_relative_to(ROOT):
        yield
        return
    parts = directory.relative_to(ROOT).parts
    if not parts or parts[0] not in _SCOPES:
        yield
        return

    # Importlib gives the tests unique names. Their helpers still use bare
    # imports (even inside test methods), so keep those bindings per study.
    cache = node.config.stash.setdefault(_CACHE, {}).setdefault(directory, {})
    original_path = sys.path[:]
    previous = set(sys.modules)
    shadowed = {key: sys.modules[key] for key in cache if key in previous}
    paths = [directory]
    if directory.parent == ROOT / "experiments":
        paths.extend(directory.parent / name for name in DEPENDENCIES.get(directory.name, ()))
    sys.path[:0] = [str(p) for p in paths]
    sys.modules.update(cache)
    try:
        yield
    finally:
        sys.path[:] = original_path
        sys.modules.update(shadowed)
        for name in sys.modules.keys() - previous:
            if "." in name:
                continue
            path = getattr(sys.modules[name], "__file__", None)
            if not path or not Path(path).is_relative_to(ROOT):
                continue
            if Path(path).relative_to(ROOT).parts[0] in _SCOPES:
                cache[name] = sys.modules.pop(name)


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report(collector):
    if not isinstance(collector, pytest.Module):
        return (yield)
    with study_imports(collector):
        return (yield)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item):
    with study_imports(item):
        return (yield)


def pytest_collect_file(file_path, parent):
    # The ledger also names unittest cases embedded in non-test scripts.
    from tools.research_ledger import EMBEDDED_TESTS
    if (file_path.parent.parent == ROOT / "experiments" and
            file_path.name in EMBEDDED_TESTS.get(file_path.parent.name, ())):
        return pytest.Module.from_parent(parent, path=file_path)


def pytest_sessionstart(session):
    # A default checkout with just pytest must not silently lose neural tests.
    if session.config.args_source.name != "ARGS":
        missing = [name for name in ("torch", "numpy", "sklearn", "morfessor", "sentencepiece")
                   if find_spec(name) is None]
        if missing:
            raise pytest.UsageError(
                "Full collection requires the research extra (missing " + ", ".join(missing)
                + "). Run uv run --locked --extra research python -m pytest."
            )
