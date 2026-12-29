"""Run individual source-pinned unittest methods in their owning interpreter."""

from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
import os
import unittest

import pytest

from .frozen_replay import historical_modules, replay_tree
from .verify_experiments import (
    CHECKPOINT_STUDIES, MODULE_COMMAND, _checkpoint_runtime, _emulator_prefix,
    _run, plan_test,
)


def pytest_addoption(parser):
    group = parser.getgroup("research replay")
    group.addoption("--checkpoint-python", type=Path, help="Python for EXP060/061 only")
    group.addoption("--skx-emulator", type=Path, help="Local Intel SDE for EXP060/061 only")


@pytest.hookimpl(tryfirst=True)
def pytest_pycollect_makeitem(collector, name, obj):
    if not isinstance(collector, pytest.Module) or not isinstance(obj, type):
        return None
    if not issubclass(obj, unittest.TestCase) or not getattr(obj, "__test__", True):
        return None
    root = Path(__file__).resolve().parents[1]
    path = collector.path
    if path.parent.parent != root / "experiments":
        return None
    study = path.parent.name
    module = f"experiments.{study}.{path.stem}"
    options = collector.config.option
    historical = module in historical_modules(study)
    checkpoint = study in CHECKPOINT_STUDIES and (
        options.checkpoint_python or options.skx_emulator)
    if not historical and not checkpoint:
        return None
    return ReplayClass.from_parent(collector, name=name, test_class=obj,
                                   historical=historical, module=module)


class ReplayClass(pytest.Collector):
    def __init__(self, *, test_class, historical, module, **kwargs):
        super().__init__(**kwargs)
        self.test_class = test_class
        self.module = module
        self.historical = historical

    def collect(self):
        for name in unittest.defaultTestLoader.getTestCaseNames(self.test_class):
            yield ReplayMethod.from_parent(self, name=name)

    def setup(self):
        root = Path(__file__).resolve().parents[1]
        study = self.path.parent.name
        if self.historical:
            stack = ExitStack()
            self.addfinalizer(stack.close)
            root = stack.enter_context(replay_tree(root, study))
        self.plan = plan_test(root, study)
        if self.module not in self.plan.command[len(MODULE_COMMAND):]:
            pytest.fail("selected test module missing from replay tree")


class ReplayMethod(pytest.Item):
    def runtest(self):
        # Keep the original node ID and execute exactly the selected method,
        # including unittest setup, teardown, subtests and negative controls.
        group = self.parent
        target = f"{group.module}.{group.name}.{self.name}"
        plan = replace(group.plan, command=(*MODULE_COMMAND, target))
        options = self.config.option
        plan = _checkpoint_runtime(plan, options.checkpoint_python)
        prefix = _emulator_prefix(plan.study, options.skx_emulator)
        cores = tuple(sorted(os.sched_getaffinity(0))[:2])
        if len(cores) != 2:
            pytest.fail("two CPU cores required for research replay")
        result = _run(plan, cores, '0', 600, prefix)
        if result.status != 'PASS' or result.discovered_tests != 1:
            pytest.fail(f"{target} replay {result.status}\n{result.stderr_tail}", pytrace=False)
