# Extracted tokenizer package: exact-source manifest

The reusable tokenizer package was originally staged in `Hugloss/classification-engine` pull request **#1458** at Git commit `91ce0666112effdcd54d5229d467a985af60d63e`. This new repository is its intended standalone source owner. The extraction is scoped to reusable text/segmentation primitives and their package tests, not to the classification task itself.

| Current path | Original path (under `packages/tokenizer-engine/`) | Original Git blob SHA-1 |
| --- | --- | --- |
| `.gitignore` | `.gitignore` | `8665bd0d471201db2d2b302c3886cc66ac5741b6` |
| `pyproject.toml` | `pyproject.toml` | `88d917ac7b724b81817756298f9522e4e259adb5` |
| `src/tokenizer_engine/__init__.py` | `src/tokenizer_engine/__init__.py` | `c91e28fbb074a87d394c9fb02879601c936a5003` |
| `src/tokenizer_engine/utf8.py` | `src/tokenizer_engine/utf8.py` | `da130cb7bde58db63295dcc0fb86cdb9d96e1033` |
| `src/tokenizer_engine/neural.py` | `src/tokenizer_engine/neural.py` | `cdfce52556826f737cf7a48e740daf09f7c957b6` |
| `tests/test_utf8.py` | `tests/test_utf8.py` | `e3281c855bf449c88a84b6ece1ddf8a7babfb41f` |
| `tests/test_neural.py` | `tests/test_neural.py` | `5867bd94d7221d76958dcf8fc74b4d53e1994a6d` |

Source and tests above were copied byte-for-byte, before any future algorithm changes. This manifest records code provenance, not validation of the original synthetic benchmark outcomes. Historical run scripts had their own frozen input hashes, class labels and training settings and must not be changed under an old experiment ID.

The former experimental `benchmark.py`, `hybrid.py`, `robustness.py`, and `variable.py` files also contain task-owned classifiers, fixture-specific labels, or experiment runners. They are **not standalone tokenizer APIs**. Existing immutable experiment files in classification-engine remain historical evidence. Future reusable variants of legacy two-split routing and residual encoders should be maintained here as independent components; historical results must never be retroactively attributed to the extracted versions.

Do not import private company texts, official source workbooks, proprietary models, private receipts, or credentials into this public repository. All research claims need source, corpus, split, license, and reproducibility scope.

Upstream: `Hugloss/classification-engine` PR #1458 (private repository). This source link may be inaccessible to public contributors; the extracted files here are self-contained.
