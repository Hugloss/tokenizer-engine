"""Private subprocess entry point for one research study's unittest modules."""

import json
from pathlib import Path
import sys
import unittest


def main(modules):
    # Match python -m unittest: use the selected checkout, including frozen
    # replay trees. Never search the live tools directory for study helpers.
    sys.path[0] = str(Path.cwd())
    loader = unittest.TestLoader()
    tests = unittest.TestSuite()
    counts = {}
    for module in modules:
        suite = loader.loadTestsFromName(module)
        counts[module] = suite.countTestCases()
        tests.addTests(suite)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    print("STUDY_RESULT " + json.dumps(dict(
        modules=counts, ran=result.testsRun, skips=len(result.skipped),
        skip_reasons=[reason for _, reason in result.skipped],
    )), file=sys.stderr)
    return 0 if result.wasSuccessful() and not loader.errors else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
