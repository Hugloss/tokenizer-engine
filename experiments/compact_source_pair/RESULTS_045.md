# EXP045 — Cross-document source-intersection reuse for exact context features

**Qualified for explicitly compiled, repeatedly compared source pairs.**
The existing uncompiled EXP042 `compare_compact_contexts`, EXP037
`CompiledMentionSource`, WSD006 `PreparedMentionContext`, and all
original defaults remain public and unchanged. This is *not* an
automatic cache or a generative tokenizer.

## Original protocol and exact-checkout qualification

[Preregistered EXP045 protocol](PROTOCOL_045.md) →
[successful original two-seed run #49384783891](https://github.com/Hugloss/tokenizer-engine/actions/runs/49384783891) →
[all original raw timing observations](RECEIPTS_045.json) →
[independent receipt and mutation auditor](audit.py).

The exact measured repository head was
`530a0642792766910c7ffdb0c450e291a77bff68`.
Both original GitHub jobs used CPython **3.11.18**,
`PYTHONHASHSEED=0` or `123`, exactly **two pinned CPU cores** [0,1],
nine alternating timing pairs per each of three **prespecified**
scenarios with three untimed warm-ups. All **108 original raw
nanosecond timings** are retained, no outliers removed and no
best-seed selection. Two separate within-job ratios are reported,
never a mixed-hardware absolute-time ratio.

Both original documents are authored fiction, not published Swedish
data. They contain 768 clauses each and independently different
source-specific tokens, plus the same 768 labeled common tokens.
Document A has **3,840 original word spans** and **1,539** distinct
casefolded word types; document B **3,072** word spans and **1,538**
distinct types. Exactly **769** word types occur in both sources.
The original UTF-8 SHA256s, full word/Unicode coordinates and all
source-file bytes are pinned in the original receipts.

Each source has **128** exact annotated mentions: 64 repeated
`bilade` and 64 unique `uniktA`/`uniktB` terms, with 256
deterministic cross-document pair IDs. Both directions were checked
independently against the original WSD006 complete context comparison
and EXP042's uncompiled compact comparator: **512/512 full nine-value
vectors per hash seed matched**, including **512 nonunit (<1)
whole-context Jaccard cases**. Both sources have 64 correct unique
vocabulary exclusions in this cohort. The exact feature-vector digest
was `6fae4d88069ce9145e11025efc9c59ad938ac2d22202b4ddd4ff1b867541dc89`
in both runs. Separate tests check empty sources, NUL, emoji,
nontrivial suffixes, multiword/punctuation focus, identical text
compiled into separate objects, reversed pair orientation, source
identity rejection, public immutability and no implicit full-token copy.

## Three equal-work comparison scenarios

| Frozen cross-document cohort | Seed | Existing EXP042 comparator | Compiled source-pair comparator | Baseline / candidate |
| --- | --- | ---: | ---: | ---: |
| Warm 256 pairs × four consumers | 0 | 22.137906 ms | **4.124022 ms** | **5.3680×** |
| Warm 256 pairs × four consumers | 123 | 14.569098 ms | **2.850029 ms** | **5.1119×** |
| **Cold** 256 pairs × four, pair intersection build included | **0** | **22.311187 ms** | **4.119155 ms** | **5.4164×** |
| **Cold** 256 pairs × four, pair intersection build included | **123** | **14.355673 ms** | **2.812241 ms** | **5.1047×** |
| Cold one pair, intersection build included | 0 | **0.025808 ms** | 0.026769 ms | **0.9641× regression** |
| Cold one pair, intersection build included | 123 | **0.013660 ms** | 0.014241 ms | **0.9592× regression** |

**Both precommitted cold-four speedup gates (>1.05×) passed**. The
first-use cost of a **single** comparison still regressed in both
seeded jobs. No production default change or automatic compilation is
justified. The two cached source objects and all 256 mention snapshots
are constructed *before timing* in **both arms**. Only the optional
source-**pair** intersection cost is included in the cold arms; this
is a **matched component comparison**, not full document parsing,
all-mention preparation or model inference.

## Why the mathematics is exact and the cache visible

EXP042 stores a public, immutable source vocabulary and per-mention
`missing_full_types`. The uncompiled cross-document route performs the
source-level intersection once **for each pair comparison**. EXP045
precompiles exactly the same common frozenset of vocabulary types
**once for two explicit, unchanged source objects**:

`I = |A∩B| - |Ma∩B| - |Mb∩A| + |Ma∩Mb|`.

The active whole-context sizes are `|A|-|Ma|` and
`|B|-|Mb|`; the union is their sum minus I.
All other eight original features are calculated through **one
shared existing nine-feature assembly helper**, not a duplicated
second implementation. The compiled object publicly exposes
`left_source`, `right_source` and `common_vocabulary`; it checks
both original source **object identities** for each comparison rather
than trusting a matching SHA256 as an authentication signal.
Swapped orientation preserves the exact symmetric output.

This does not allow cross-model or cross-version cache reuse, source
mutation, silent text normalization, independent source rights
verification or an inferred word meaning. Explicitly build a new
source-pair snapshot when either input source changes.

## Limits

All observations are from fictional, vocabulary-rich documents with
many repeated **same-two-source** comparisons. A different source
vocabulary size, pair topology or number of consumers may have a
different break-even point. Peak process memory was not measured.
No real Swedish accuracy, morphology/compound segmentation,
learned tokenizer, causal language-model bits-per-byte, pretrained
codec performance or vLLM throughput claims follow. Historic EXP042's
single-mention cold regression remains valid and is not overwritten.
