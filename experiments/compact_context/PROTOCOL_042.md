# EXP042 — Compact full-context evidence without per-mention full-token copies

**Preregistered before implementation, benchmark timing, and receipt inspection.**
Base `main`: `3af075605244a93d1dfdce8e7aab855af235bef9`. This is a separate, *opt-in* consumer path;
EXP037's full `PreparedMentionContext`, EXP036's `CompiledContextSets`,
WSD006 defaults and all original receipts remain source-faithful.

## Motivation and exact claim

For a document with W extracted words and M annotated mentions,
EXP037 prevents M repeated source word walks but still constructs
`full_tokens` (O(W) storage and copying **per mention**).
EXP032/036 consumers then construct a full-token `frozenset` for each
mention merely to compute the whole-context Jaccard feature.

A new `CompiledCompactContextSource` must derive public immutable,
caller-visible **document-level token counts and the full vocabulary**
from an EXP037 `CompiledMentionSource` without rereading
`ContextDocument.words`. The source is not authenticated if forged.
For each span, the compiled source keeps only the **small exclusion
evidence** (which token types disappear when their complete occurrence
count lies inside the focus) plus the original local window/bigram/
character-trigram sets and exact Unicode/UTF-8 offsets. It must not
materialize the full-token tuple unless the caller explicitly requests it.

A new `compare_compact_contexts` must return **exactly the same nine
named values** as `compare_prepared_contexts` and
`compare_compiled_contexts`, for both same-source and cross-document
pairs. The whole-context vocabulary of a mention equals:
`document_vocab - types_fully_removed_by_overlapping_focus_words`.
Never assume that a removed word is unique unless a source frequency
count proves it. A same-index fast path may reuse document vocabulary
cardinality; a cross-index path must use exact set algebra and cannot
rely on hash equality as proof of document identity.

Public source-exposing APIs: `compile_compact_context_source(document)`
and `compile_compact_context_from_index(index)`, returning
`CompiledCompactContextSource` with `index`, `source_sha256`,
`vocabulary`, immutable read-only `token_counts` and `prepare(span)`;
the resulting frozen `CompactMentionEvidence` exposes original
coordinates, local evidence and `missing_full_types`. Any adapter to
old `PreparedMentionContext` is *explicit and expensive* and must be
clearly named `materialize_prepared()`, never implicit.

The existing module/root import contracts and defaults remain unchanged:
this does not train a tokenizer, normalize original Unicode, infer word
senses or modify any source text.

## Frozen correctness and adversarial controls

- One authored 768-clause **single** ContextDocument with 8 repeated
  words (Swedish accents, `Straße` and an emoji), 768 occurrences of
  `bilade`, and exactly 768 independently authored unique alphanumeric
  tokens `unikt0000` ... `unikt0767`. Select 64 `bilade` spans at
  stride 12 and 64 unique-token spans at stride 12: 128 mentions.
- Fixed 256 pair IDs `(i%128, (17i+11)%128)`; compare both orders:
  **512 full nine-value vectors**, not only the whole-Jaccard scalar.
- Assert complete exact equality against two independent existing
  public APIs: `prepare_mention_context + compare_prepared_contexts`
  and EXP037 `index.prepare + EXP036 compare_compiled_contexts`.
  Document source SHA256, byte offsets and span matches must be exact.
- Separate adversarial unit controls: NUL, emoji, combining marks,
  casefold expansion, no words/empty context, overlapping spans within
  word/whole document, multiword and punctuation focus, duplicate tokens
  vs unique focus tokens, cross-document and separately compiled
  same-text sources, misordered/forged source word spans, wrong types,
  tampered focus text, frozen/public views.
- Instrument `document.words`: source compiler one walk, preparing
  128 contexts and comparing 512 pairs require **zero more original
  word-span walks**. Prove compact preparation doesn't create full
  original full_tokens by inspecting the new frozen fields.
- All source read rights remain caller responsibilities; no user or
  publisher data is bundled.

## Performance qualification

- Python 3.11, **exactly two pinned allowed CPU cores** using
  `sched_setaffinity`. Two independent exact-checkout jobs:
  `PYTHONHASHSEED=0` and `123`; reject unsupported environments.
- Three frozen workloads, **nine alternating timing pairs** per workload
  and seed, three untimed warm-ups, GC disabled only during timed code,
  raw `time.perf_counter_ns()`, no outlier removal: **108 total raw
  timings** across both seed jobs.
- `warm_many`: precompile common EXP037 index and EXP042 source; each
  arm prepares **128 source mentions** and compares the same
  **256 pair vectors** through its own fully prepared representation.
  EXP037+EXP032/036 uses `compile_context_sets` and
  `compare_compiled_contexts` (baseline); EXP042 uses compact
  contexts and `compare_compact_contexts` (candidate). All preparation
  including full set compilation is counted equally for both.
- `cold_many`: same workload but each arm also constructs its source
  index (both from the same existing `ContextDocument`); EXP042
  additionally builds global type counts. No document tokenization
  cost charged to either arm.
- `cold_one`: compile index, prepare one explicitly unique focus
  (no full-token list in candidate) and compare the focus with itself;
  old source preparation + full set compilation vs compact source
  initialization + compact preparation. Preserve potential regression.
- Always return a deterministic checksum of the **entire nine-element
  vector** for every comparison, not just whole-word Jaccard.
- Acceptance: **cold_many** candidate speedup >**1.05× in both hash
  seeds**, with all 512 parity vectors and source identities matching.
  Warm gains do not override a cold-multi regression. Cold one-off
  findings never justify a default change. Public API remains explicitly
  opt-in even if qualified.
- Save full receipt including exact source/fixture SHA256, CPU set,
  Python and hash seeds, original raw timing pairs, medians, parity
  digest and negative controls. Independent auditor with source pins
  and mutation controls, complete historical EXP032/036/037/038
  compatibility audits, remove short qualification CI before merge.
- No unsupported claim of lower **peak process memory** without an
  isolated equivalent-work memory benchmark. A reduction in retained
  full tuple *references* is not a measured total-heap saving.

## Strict limitations

This is **synthetic context-feature engineering**, not real Swedish
word-sense accuracy, compound morphology, BPE/Unigram quality,
causal language-model bits-per-byte, pretrained tokenizer throughput,
or production inference latency. Never rank unrelated component
workloads as if they were identical. Preserve failed or interrupted runs.

## Administrative identifier amendment (before viewing timing outcomes)

The original pre-timing protocol was committed as EXP039 at Git commit
`79813a2c3b0f1757cd49625f22361b16fa2f8758`. Two independent
concurrent PRs #56 and #57 subsequently appeared using that same
experiment identifier. This unrelated context-evidence study is now
**EXP042**. The hypothesis, fixed source fixture, exact 512-vector parity
checks, two hash seeds, timing workloads, and 1.05× gate remain **identical**.
The original protocol and candidate remain in Git history. Any complete
measurements from the temporary pre-renumber workflow must be archived
**separately** and cannot replace the renamed study's official gate.
