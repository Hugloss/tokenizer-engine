# Read-budget verification

Source commit 818280d8c31fd24ef93b18cabb3560a1b6c262d2. Local git hash-object matched archive_identity.py 957d9fd804e515524adb641d07dc93c391b5fcca and test_archive_identity.py 4277f3b29ae999d00403f5f0dd953dc0bc534f63.

Independent oracle: cross archive sizes 1..32, fixed maximum bytes per read 1..8, budgets 2..34. Acceptance iff ceil(size/short_read_limit)+1 <= budget. Verify returned bytes and actual read count <= budget. All 8448 cases passed per hash seed 0,17,123 (25344 total), taskset -c 0,1. Committed unittest suite passed 5/5 per seed (15 total). Isolated two-file execution, not full checkout. No hosted CI invoked.

Limitations: oracle covers valid short-read streams only; no wall-clock bound, no decompression or publisher authentication. Final bytes conversion still allocates a second archive-sized buffer. No original data or prediction fits.
