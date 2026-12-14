# EXP049 — Preprojected missing types: original negative exact benchmark

**Result: reject production API promotion.** The original full nine-field
candidate was mathematically correct, but **all six preregistered cold 256-pair
tests regressed**. The previously merged EXP045 explicit source-pair
comparator remains preferred for measured repeated cross-document work.

## Original protocol, arithmetic erratum and exact source

[Original precommitted EXP049 protocol](PROTOCOL_049.md), initial commit
`2fb709389ce3a76fa8eec8466ed1b8e4a22025ec`,
[transparent sample-count erratum](AMENDMENT_049_01.md),
[successful exact-checkout two-seed run #49388850402](https://github.com/Hugloss/tokenizer-engine/actions/runs/49388850402),
[complete raw timing receipts](RECEIPTS_049.json), and
[independent corruption-controlled auditor](audit.py).

The original timed GitHub head is
`8efa69aea54a2570be76943e33a3e825ea11bbb1`.
Both completed jobs used CPython **3.11.18**, hash seeds **0/123**, pinned
CPU affinity **[0,1]**, nine alternating timing pairs and three untimed
warmups per scenario. The authored data is the exact original EXP045
two-document fixture: 768 clauses per source, 1,539/1,538 distinct word
types and 769 shared types; all complete input source and file hashes
are pinned in the receipts.

There are three original predefined focus families:
`unique_loss` (64 genuine source-exclusive missing types),
`shared_loss` (128 genuine shared missing types), and `no_loss`
(repeated `bilade` focus; zero missing types), each with 128 frozen
mentions per document and 256 fixed cross-document comparison pairs.
**512/512 complete nine-field original WSD006/EXP042/EXP045 feature
vectors matched per family and seed**, including reversed orientation,
source SHA256, preserved Unicode/UTF-8 offsets and all original neighbor,
local bigram and char-trigram features. No external Swedish dataset.

**Post-measurement arithmetic erratum:** the original protocol mistakenly
wrote 162 total timings across both seeds. The actual *unchanged*
precommitted design contains **162 original timings per seeded job**,
**324 total** (2 seeds × 3 cohorts × 3 scenarios × 2 arms × 9 rounds).
No tested cohort, threshold, timing schedule or receipt was modified.

## Complete observed latency ratios (EXP045 original ÷ EXP049 candidate)

| Original frozen workload | Seed 0 | Seed 123 |
| --- | ---: | ---: |
| `unique_loss`, **warm 256** | 1.0215× | 1.0118× |
| `unique_loss`, **cold 256 including bind** | **0.7809× regression** | **0.7986× regression** |
| `unique_loss`, **cold one** | **0.6455× regression** | **0.6164× regression** |
| `shared_loss`, **warm 256** | 1.0345× | 0.9855× regression |
| `shared_loss`, **cold 256 including bind** | **0.8063× regression** | **0.8061× regression** |
| `shared_loss`, **cold one** | **0.6432× regression** | **0.6163× regression** |
| `no_loss`, **warm 256** | 1.0216× | 0.9886× regression |
| `no_loss`, **cold 256 including bind** | **0.7812× regression** | **0.8078× regression** |
| `no_loss`, **cold one** | **0.6419× regression** | **0.6353× regression** |

The frozen promotion criterion was **>1.05× on cold 256 comparisons
for every one of the three cohorts and both hash seeds**. It passed
**0/6** required comparisons. Even warm use never exceeded 1.05×
in any completed case. The bound immutable projection has to be
constructed for each original mention; on this workload that cost
outweighed eliminating three small set intersections per pair.

## What was retained, without introducing slower production code

The exact mathematical identity
`|A∩B| - |(Ma∩C) ∪ (Mb∩C)|`, where
`C=A∩B`, is correct and explicit. The initial candidate was
implemented at `src/tokenizer_engine/projected_source_pair.py`
and passed correctness checks. After it failed the frozen
performance gate, that original source was **removed from the
production package** and retained in an isolated runnable experiment
under [candidate.py](candidate.py), with [dedicated exact tests](test_candidate.py).
The original source SHA256 is preserved in the frozen receipt and the
original timed commit. The later relocation changes imports but does
**not** retroactively alter the historical benchmark source identity
or original timings.

All **324 original nanosecond timing values**, negative cases,
same-source/foreign-source protections, explicit immutable
projections and source-byte identities remain independently auditable.
No hidden/global cache, automatic admission policy, changed original
EXP045 API or default implementation was introduced.

## Limits

These are synthetic source-level context-feature timings, not trained
word-sense prediction, compound segmentation, model tokenization,
language-model loss, real Swedish generalization, peak memory or
vLLM inference. A future alternative could try a cheaper projected
binding mechanism, but must be a **separate preregistered
experiment** rather than retuning this failed gate posthoc.
