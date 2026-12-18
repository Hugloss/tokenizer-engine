# SEM002 regression verification

Following the independent oracle in RESULTS_SEM002_OVERLAP.md, reconstructed test_source_identity.py matched Git blob c7641a9ffda3d4fbc6f6526cd4fbb8f89654a2d1 and source_identity.py matched 96c4a29e28187806c9669b2d2f5d29d6cba4574c. In the isolated two-file directory, `PYTHONHASHSEED=$seed taskset -c 0,1 python -m unittest -v` passed 3/3 tests for each seed 0,17,123. No full checkout or original-data training. No hosted CI invoked.
