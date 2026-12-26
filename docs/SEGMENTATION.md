# Segmentation primitives (F5)

`src/tokenizer_engine/segmentation.py`: candidate boundaries
(paragraph 0.95 / sentence 0.8 / line 0.6 heuristic strength, never
probabilities) over F3 sentence spans, and a reversible partition of
the exact source. Short records (<280 chars by default) are never
split; callers opt out explicitly. Joining segments reproduces the
input exactly. Both entry points check the nonnegative integer
`min_chars` and the `min_strength` range of 0 through 1 even on empty
and short records. Segment annotations fingerprint both settings.

Boundaries, not chunking policy: whether segments help a downstream
task is F6/G-series ablation territory, and split/no-split accuracy
on gold remains the open F5 gate. Authored fixtures only
(`tests/test_segmentation.py`). Contract kind `segment` is
unregistered in 0.1.0 (flagged per D4); `sentence` was not reused
because a segment may contain several sentences.
