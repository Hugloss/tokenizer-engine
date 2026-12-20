# Integration post-review

Reviewed five committed Python files at fbd40cf6868996b48299515e027b48ae2d2011f1. Executed a manually transcribed local equivalent of qualify.py with six independently authored unittest checks, twice (default and PYTHONHASHSEED=2): 6/6 each, 12/12 total. These are not executions of the exact committed test modules.

Checks: reordered multiset rejection, duplicate multiplicity, same source/different target, baseline metrics, subprocess CLI rejection and partial overlap reporting, Unicode canonical-equivalence limitation.

The Unicode probe confirms that precomposed ä and decomposed a + combining diaeresis are distinct row keys. This is correct for exact surface accounting but insufficient for detecting canonically equivalent split copies. Recommend separate NFC overlap diagnostic, preserving raw strings and hashes; do not silently normalize training data. No claim of document independence.

Direct git ls-remote https://github.com/coastalcph/histnorm.git HEAD failed with DNS resolution error. No authentic corpus retrieved, no historical accuracy measurement, no full repository suite execution.
