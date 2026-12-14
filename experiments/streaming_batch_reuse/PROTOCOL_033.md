# EXP033 — Explicit streaming batch preparation with repeated-word reuse

**Frozen before implementation/measurement.** Baseline merged main:
`ee3421541eb4fda709b70e2ee1e0618e19171e8c` (EXP031).

## Hypothesis and implementation scope

Multiple consumers may request full conservative lexical evidence for the same
surface string across a batch. Calling `prepare_streaming_compound` for every
occurrence repeats expensive trie and dynamic-programming work. Expose a
**caller-owned opt-in** `prepare_streaming_batch(tokenizer, words)` that
consumes the original word iterable once, prepares each distinct exact surface
once, and provides immutable, pickle-compatible `at(position)` and
`for_word(word)` access. Do not normalize Unicode, lower-case, or conflate
different word surfaces. No process-global hidden cache, mutable MappingProxy
pickle regression, cross-instance state or changes to original tokenizer
implementations. Preserve original order, repeated occurrence identity,
conservative known-whole-word abstention, all k1/3/8/16 analyses and decisions,
complete SHA256 snapshots and no codec or extra lexical traversal on replay.

Publish explicit duplicate counts and source-position work. Check physical
`_edges` callbacks on a separately instrumented subclass rather than infer
savings from annotations. Avoid consumer-visible dictionary mutation and allow
empty batches. Validate plain string input and bound total batch occurrences.

## Frozen benchmark

Standalone Python 3.11, **exactly two CPU affinity cores**, hashseed 0;
seven rotated paired A/B rounds per cohort on one initialized tokenizer.
Both arms perform equal public work: prepare all occurrences and consume
full original snapshots plus k3 decisions. **A** performs an independent
`prepare_streaming_compound` for every occurrence; **B** performs
`prepare_streaming_batch` then accesses each identical occurrence by index.
Include preparation and replay access in every timed sample; do not compare a
warm existing batch with a cold direct call.

Use only self-authored fictional lexicons and words; freeze five cohorts:
1. `sparse_repeat`: 16 unique sparse words, four occurrences each.
2. `dense_repeat`: 3 unique repeated-character ambiguities of lengths
   12, 16, 20, four occurrences each.
3. `unicode_repeat`: 12 unique Unicode/emoji/linker words, four occurrences.
4. `unknown_repeat`: 16 absent words, four occurrences each.
5. `unique_control`: 16 different sparse words, one occurrence each
   (**negative control**; deduplication may regress).

The `sparse_repeat` and `unique_control` source vocabulary is unchanged across
cohorts. Report median A/B, raw individual timing ns, exact output match
counts, actual physical source callbacks A and B, cold build costs,
source hashes, corpus hashes and any negative outcomes. Primary criterion:
all four repeated cohorts >=1.05× against the equal-work direct arm and
complete exact public equality. Unique-only regression is not concealed or
used as an artificially favorable denominator; no default adoption even
if the threshold passes.

## Validation / research boundaries

Independent tests for duplicate positions and identity, unsorted input,
Unicode normalization lookalikes, unknown and empty strings, known-whole
collision safety, generator consumed once, invalid types, max size, tuple
immutability, pickle compatibility, no extra `_edges` on lookup.
Run under at least two hash seeds; preserve original timing receipt and failed
controls. No real Swedish segmentation, word sense accuracy, language-model
loss, SentencePiece latency, vLLM throughput or peak-memory gain is claimed.
Document when opt-in amortization is useful vs unique/cold batches. Keep the
default `CompoundTokenizer`, EXP027/EXP028/EXP030 rankers, and EXP031
single-word adapter source-identical.
