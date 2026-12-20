# ZIP member verification

Source commit 39432b624167e0b2e9b6a174a5eaa4a9fcd9397e. Reconstructed files matched git hash-object: zip_members.py f3b0f085c3df2d49622bfd3c1ae84cd4649f35c4; test_zip_members.py 63e78b406138b5104be1037598d46f59c56c6277.

Independent valid ZIP oracle: two members a,b, lengths independently 0..4, selections (a), (b), (a,b), (b,a), budgets 1..9. Compare returned mapping to original bytes and accept iff selected lengths sum <= budget. 900 cases per seed 0,17,123; 2700 passed with taskset -c 0,1. An initial unrestricted-affinity run also passed but is excluded from reported standardized count. Committed unittest suite passed 4/4 per seed (12/12), runtimes .003,.001,.002 s. Isolated two-file execution, not native checkout.

No original dataset, model fit or hosted CI. Valid ZIP fixtures do not establish strict decompression CPU or peak memory bounds, malformed stream safety, or publisher authenticity.
