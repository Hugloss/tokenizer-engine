# SEM002 archive integrity verification

Source commit dc6e51a61f1cd47e69666fc22efe80e96e161706. Reconstructed archive_identity.py and test_archive_identity.py matched Git blobs 39170b7f2feee046a61d404ecec8366cef465fdf and effa911406ecfd9c15617cd393d764ab4a7965d7.

Independent controls on taskset -c 0,1: sizes 1,3,65535,65536,65537,150000; ordinary BytesIO and one-byte reads; valid bytes, truncation, appended byte, changed first byte. 48/48 passed. Combined isolated directory unittest discovery (archive and source overlap) passed 7/7 per hash seed 0,17,123; explicit test_archive_identity rerun passed 4/4 per seed. 33 test executions total. Only the two archive files were hash-verified in this continuation.

Limitations: no native full checkout, no publisher archive, no model fit. Byte budget does not bound read-call overhead or peak memory. Expected digest trust is external. No hosted CI invoked.
