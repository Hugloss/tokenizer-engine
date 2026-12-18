# Partial native verification

Source commit: `aeebdd101f3ea2a6ad5bfc4e6c14cbd21eaca3c8`.

Direct GitHub checkout failed due to DNS resolution. The polarity module was retrieved through the GitHub connector, copied into a local Python environment, and verified with `git hash-object`: `8ac5138e2efd9f9495a17beef6fb3d87c91677d9`, matching the committed blob.

Native Python direct assertions passed 8/8 controls: ordinary exclusion (2), additive constructions (2), scope resets (2), idiom (1), character mask offsets (1). These are direct assertions reproducing the committed test expectations, not execution of the complete unittest suite. No full benchmark, relationship parity, or production accuracy claim is made.

Remaining: verify other source blobs, execute full tests and 13-method runner, compare receipts, preserve discrepancies and repeat post-review.

## Relationship extraction — additional native check

Python 3.13.5, source retrieved from `e2f8e80e2b82f896a83ad91621d67b19c902b92f`. Local `git hash-object relationship_diagnostic.py` matched GitHub blob `22c09ad7fa6c531839ca91a4029ff0b981bbd011`. Four direct assertions passed: positive repair versus negated sales, exact object span, nearest reviewed activity, and no cross-sentence binding. This is partial native verification, not the full suite.
