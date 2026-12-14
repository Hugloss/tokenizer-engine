"""Import the original frozen EXP018 fixture by path; never copy its generator."""

import importlib.util
from pathlib import Path

FROZEN_SOURCE = Path(__file__).parents[1] / 'stable_compound_rank' / 'benchmark.py'
SPEC = importlib.util.spec_from_file_location('_exp018_frozen_fixture', FROZEN_SOURCE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError('EXP018 source fixture is unavailable')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
ARMS = MODULE.ARMS
WORDS = MODULE.WORDS
fixture = MODULE.fixture
frozen_digest = MODULE.frozen_digest
