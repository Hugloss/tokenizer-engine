# Extracted tokenizer package: exact-source manifest

The initial public import is commit `40b1b89ceaa7a2d6f7f0bb98b327dd3e78d55731` in this repository. It includes the reusable text and segmentation primitives and their package tests. To verify a file, run `git rev-parse 40b1b89:src/tokenizer_engine/utf8.py` with the corresponding path from the table.

| Path at import | Public Git blob SHA-1 |
| --- | --- |
| `.gitignore` | `8665bd0d471201db2d2b302c3886cc66ac5741b6` |
| `pyproject.toml` | `88d917ac7b724b81817756298f9522e4e259adb5` |
| `src/tokenizer_engine/__init__.py` | `c91e28fbb074a87d394c9fb02879601c936a5003` |
| `src/tokenizer_engine/utf8.py` | `da130cb7bde58db63295dcc0fb86cdb9d96e1033` |
| `src/tokenizer_engine/neural.py` | `cdfce52556826f737cf7a48e740daf09f7c957b6` |
| `tests/test_utf8.py` | `e3281c855bf449c88a84b6ece1ddf8a7babfb41f` |
| `tests/test_neural.py` | `5867bd94d7221d76958dcf8fc74b4d53e1994a6d` |

Source and tests above were copied byte-for-byte, before any future algorithm changes. This manifest records code provenance, not validation of the original synthetic benchmark outcomes. Historical run scripts had their own frozen input hashes, class labels and training settings and must not be changed under an old experiment ID.

The former experimental `benchmark.py`, `hybrid.py`, `robustness.py`, and `variable.py` files also contain task-owned classifiers, fixture-specific labels, or experiment runners. They are **not standalone tokenizer APIs**. The original experiments remain historical evidence in the upstream repository.

The public import of `src/tokenizer_engine/legacy_pooling.py` (Git blob `e27af42e07bf8f0a52aab38b2a804dc459a03eda`) preserves `segment_weights` from the original character pooling experiment and `candidate_means` and `pool` from the hybrid experiment. These mathematical routines match the frozen originals; their original architecture/task heads and fixtures were **not** moved. `src/tokenizer_engine/encoder.py` extracts the common embedding/residual-convolution pattern as a reusable new class, not a byte-for-byte compatible pretrained model implementation. No classifier performance claim or checkpoint compatibility is transferred by that refactor.

The public repo's additional legacy/encoder tests were newly committed and have **not** been executed against the exact new repository checkout in this session. Keep the two separate evidence levels: 48/48 historical focused checks at the old exact source, and migrated/new public branch requiring its own execution before promotion.

Do not import private company texts, official source workbooks, proprietary models, private receipts, or credentials into this public repository. All research claims need source, corpus, split, license, and reproducibility scope.
