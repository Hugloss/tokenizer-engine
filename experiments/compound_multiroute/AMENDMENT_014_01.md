# EXP014 post-hoc amendment 01 — Path-insensitive SentencePiece model fingerprints

**Amendment frozen after the primary four-model token benchmark.** The original model-token metrics, training settings, source fixture and raw results remain unchanged; this is a **separate model identity/provenance diagnostic**. It was prompted by observing that multiple successful local fits had different .model SHA-256 values despite identical token totals.

Question: do temporary training/model filenames embedded in SentencePiece serialized model metadata explain at least part of the binary SHA divergence? The follow-up diagnostic will train two raw BPE512 models on byte-identical copies of the unchanged EXP008 corpus in distinct temporary directories, using the same two-core trainer flags. Retain (a) raw .model SHA-256, (b) full learned piece/score/type ordered lists equality, (c) a *path-metadata-only* canonical SHA-256 that clears exactly the `trainer_spec.input` and `trainer_spec.model_prefix` fields of a parsed ModelProto before deterministic reserialization.

If the canonical digests disagree, preserve that as evidence of actual non-path variation. If they agree, claim only that those two protobufs are identical after clearing the two path fields, **not** that all possible training runs are reproducible, that compiler/hardware determinism is established, or that different tokenizer model families are comparable.

After this diagnostic, add an optional canonical fingerprint to future EXP014 replay receipts, preserving the original raw binary hash too; do not overwrite existing receipts. The canonical transformation is for **comparison only** and must not be used to replace or silently rewrite production model bytes. Keep protobuf/SentencePiece imports confined to experiment code. Include a focused test that metadata paths differ but canonical hashes and learned vocab contents match.

No new hyperparameter search, changed training text, changed test cohorts, new token-efficiency claim, or conditional test selection is authorized by this amendment.
