# SEM001 focused verification

Verified source commit d765090eb1e8e012bd2bf7e1d4e13ef10653070b. Local git hash-object matched all five committed Python blobs: metrics ee9b5870c8c51a835c946f2bd724634e91de194f; test_metrics af2dd9d191af3a5b61daa8026e5c3c8b808c6b28; test_paired a652306ab4284e5fd03338f93ae1ce223337a513; alignment 175f4d4daba338d84b1bb1f5fe54c73f43704825; test_alignment d182c1b8f7f16becd0000d6851c7ff0cac9054c8.

From the isolated source directory, `PYTHONHASHSEED=$seed taskset -c 0,1 python -m unittest -v` passed 8/8 tests for each seed 0, 17, 123 (0.640, 0.660, 0.622 seconds respectively). These are verification timings, not speed benchmarks. 729 agreement populations, 19683 paired populations and 216 alignment permutations per run.

Limitations: focused source subset only, not a full native checkout. Case IDs do not authenticate dataset content or split. No publisher archive admitted, no model fitted, no production changes, no accuracy improvement claim. No hosted CI invoked by these local tests.
