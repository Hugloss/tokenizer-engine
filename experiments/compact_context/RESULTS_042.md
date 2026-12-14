# EXP042 — Compact source vocabulary for exact nine-feature context reuse

**Qualified for explicit opt-in repeated-context consumers, not for default
single-mention routing or a trained tokenizer.** The original WSD006
`PreparedMentionContext`, EXP037 `CompiledMentionSource`, and EXP036
`compare_compiled_contexts()` remain unchanged.

## Research history and original checkout qualification

[Original pre-timing protocol and EXP042 renumbering amendment](PROTOCOL_042.md).
Initial protocol commit `79813a2c3b0f1757cd49625f22361b16fa2f8758`
was labeled EXP039 before discovering unrelated concurrent EXP039 PRs #56
and #57. The hypothesis, benchmark arms, source fixture, limits,
thresholds and hash-seed jobs were unchanged. The original source
remains in Git history.

**Official qualified exact checkout:**
`0ff4741d96853dd3ba2a61412601efc2c8af0be3`,
[GitHub Actions #49383070747](https://github.com/Hugloss/tokenizer-engine/actions/runs/49383070747).
Its complete **108 raw samples** (two seeds × three scenarios × two arms ×
nine alternating rounds) are in [`RECEIPTS_042.json`](RECEIPTS_042.json).
Both independent jobs ran CPython **3.11.18** with exactly two pinned
CPUs **[0,1]**, hash seeds **0/123**, three untimed warm-ups per arm,
no discarded timings, one immutable original fixture and source-byte
hashes. The primary precommitted **cold-many >1.05×** gate passed in both.

Five additional complete two-seed timing runs were triggered during
the experiment-number correction, before the temporary workflow was
removed. All **540 other original raw timing observations** are archived
in [`PRE_RENUMBER_042.json`](PRE_RENUMBER_042.json) with their
**different original source-file hashes, commits and run/job identities**.
These replays are incidental and not part of the preregistered
acceptance analysis. None was selected to override the official result;
the 12 complete job receipts are audited independently.

## Exact synthetic input and output contracts

- One authored 768-clause source with Swedish-like diacritics,
  `Straße`, an emoji and **768 independently named unique tokens**.
  The original document contains **2,880 word occurrences** and **776
  distinct case-folded word types**.
- 128 anchored mentions: 64 repeated `bilade` plus 64 unique
  `uniktNNNN` words, with original source SHA256
  `f73899a451089877200f1f449140afd66010df956a1a2f65d20785c9d6fc8247`.
- 256 fixed pairs in both directions produce **512 whole nine-vector
  equality checks per seed** against BOTH original public WSD006
  `compare_prepared_contexts()` and EXP036
  `compare_compiled_contexts()`. All **512** per official seed passed,
  and **all 512 whole-Jaccard controls were nontrivial (<1)**.
- The complete original equality digest matched both official seed jobs:
  `b5f570e081728903845a268410a6d6df2d5c47421c921758efba4a9a5eee5cdf`.
- Exactly 64 compact mentions had missing full-context vocabulary
  types; each unique term was removed only when **all** its source
  occurrences overlapped the focus. All other source/focus byte offsets,
  local windows, neighbors, bigrams, character trigrams and original
  positional features were unchanged.
- Separate adversarial unit controls include two independently compiled
  sources of the same text, genuinely different documents, multiple
  occurrences of the same excluded word, emoji/NUL, partial/multiword
  overlaps, entire-document spans, zero word sources, forged
  annotations, immutable public token counts and an original
  `document.words` traversal sentinel.

## Measured original component latency (millisecond medians)

| Exact cohort | Seed | EXP037+036 full | EXP042 compact | Full / compact |
| --- | --- | ---: | ---: | ---: |
| Warm 128 mentions + 256 nine-vector comparisons | 0 | 14.111285 | 4.019210 | **3.5110×** |
| Warm 128 mentions + 256 nine-vector comparisons | 123 | 7.556454 | 2.243927 | **3.3675×** |
| **Cold** 128 mentions + 256 comparisons, source included | **0** | **16.072273** | **5.458248** | **2.9446×** |
| **Cold** 128 mentions + 256 comparisons, source included | **123** | **8.201285** | **2.908298** | **2.8200×** |
| Cold one unique mention + one self-pair | 0 | **1.171504** | 1.270721 | **0.9219× regression** |
| Cold one unique mention + one self-pair | 123 | **0.567376** | 0.619073 | **0.9165× regression** |

All times include construction of each arm's **representation**; the
warm arms start from prebuilt immutable EXP037 index / EXP042 compact
source and the cold arms include their source builds. The original
`ContextDocument.from_text()` call is already completed for both arms
before timing. Whole-feature parity and original Unicode/UTF-8
coordinates are checked **outside** timed work. Two independent
seeded ratios are more meaningful than comparing raw times
between different CI jobs.

All five incidental pre-renumber complete paired jobs also reported a
cold multi-mention speedup (about **2.90–3.11×** across their 10 seed
jobs), warm ratios about **3.41–3.67×**, and **all** single-mention cold
controls regressed (roughly **0.90–0.94×**). This is only
secondary descriptive evidence, not an enlarged prespecified trial.

## Mechanism and strict scope

EXP037 still stores every source word **once** in its shared
`folded_words`. EXP042 compiles a public, read-only frequency mapping and
whole vocabulary from that existing index. For a focus span it counts
**only the excluded word interval** and marks each type absent only
if every original occurrence was excluded. It stores a tiny missing
type set and short local feature sets rather than a full-token tuple.

The whole-context Jaccard numerator is obtained by exact set algebra;
for two contexts on the same *source instance*, only the
missing-type sets need to be combined. For distinct compiled sources,
normal set intersections plus inclusion/exclusion preserve exact values
without assuming a matching SHA256 proves object identity. The public
`CompactMentionEvidence.materialize_prepared()` adapter makes old
full-token tuples **only when explicitly requested**.

The compact source and snapshot retain the original document
fingerprint, exact Unicode/UTF-8 offsets and all original local evidence;
there is no global cache or learned classifier. Yet the compressed
representation is **not the original public dataclass**. Existing users
retain the old API, and new consumers must opt in explicitly.
It does not prove a reduction in **peak process memory**, as no matched
memory/allocation benchmark was run. It is also not a linear-size
global evaluator for arbitrary document pair topologies.

## Evidence limitations

No real Swedish word-sense prediction, compound-boundary accuracy,
causal language-model bits-per-byte, pretrained tokenizer throughput or
production vLLM performance was evaluated. The authored case is
synthetic and relatively vocabulary-rich; other work, especially
one-shot or very small documents, may regress. Preserve the negative
cold-one observations rather than turning this into automatic routing.
The independent receipt auditor retains historical EXP032/036/037/038
negative and positive evidence unchanged.
