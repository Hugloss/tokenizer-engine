# EXP037 — Prepare many contextual mentions from one source-word traversal

**Frozen before candidate implementation, timing or receipt inspection.**
Base `Hugloss/tokenizer-engine` `main` at
`abf3fda5f17c739592ac91cde38b23aa5384b211`.
This study changes no current WSD default, scoring policy, compound
implementation, real Swedish dataset or existing experiment receipts.

## Motivation, public contract and hypothesis

`ContextDocument.from_text()` already extracts `document.words` once,
but the existing `prepare_mention_context(document, mention)` loops across
**all word spans twice per mention** to derive left and right casefold
context tuples. On many independent annotations in the same source, that
repeated source inspection is unnecessary.

Add an **opt-in**, standard-library-only `CompiledMentionSource` and
`compile_mention_source(ContextDocument)`. The compiler must traverse the
original `document.words` iterable **exactly once**, retaining original
source reference, SHA256, and three **public immutable tuples**:
`word_starts`, `word_ends`, `folded_words`. Its
`prepare(mention)` searches the numerical coordinate tuples using
`bisect_right(word_ends, mention.start)` and
`bisect_left(word_starts, mention.end)`, rather than traversing source
word spans. It must return an **exact original
`PreparedMentionContext`** with unchanged nine feature semantics,
codepoint/byte offsets and conservative exclusion of *all* overlapping
word spans, including multiword, punctuation-containing or interior
annotations.

Do not alter `ContextDocument`, `prepare_mention_context()`, the
frozen EXP032/036 APIs, or any defaults. Consumers must explicitly reuse
the source index across mentions; no hidden or global caching. All derived
tuples and original source must be readable by downstream callers.
`full_tokens` still materializes its complete original historical tuple
per result, so this is not claimed to eliminate all O(words×mentions)
copying or memory consumption.

## Preregistered synthetic correctness fixture

A single authored Unicode text of **768** repeated clauses, each
`<word> bilade <word>` with deterministic eight-form fictional
vocabulary including `Åsa`, `snö`, `träd` and `🐎`, joined with
spaces and punctuation. Its `ContextDocument` is constructed once,
then select exactly **128** exact `bilade` original word mentions via
the existing `surface_index` at deterministic stride. Entire fixture,
128 mention offsets and final inputs must be source hashed before timing.
The repeated clauses and punctuation are deliberately fictional.

- **128/128 exact full dataclass outputs** per run, including every
  component tuple, original hash, Unicode/byte source offsets, local
  bigram/trigram evidence and relative position; compare the historical
  `prepare_mention_context` output with every opt-in result.
- Add independent tests for arbitrary punctuation/multiword,
  inside-token focus, no-token/empty contexts, emoji, NUL, casefold
  expansion (`ß`), duplicate mentions, boundary placement and invalid
  spans/types; reference original public implementation only.
- An instrumented source iterable rejects a second traversal:
  compilation may iterate source `words` once, and 128 preparations
  plus repeated downstream comparisons must iterate it **zero more**
  times. Exact frozen offset tuples must be exposed, not hidden.

## Reproducible performance protocol

- Exactly **2 pinned CPU cores** using `os.sched_setaffinity`, terminate
  if unavailable or fewer CPUs; Python 3.11 standard-library-only.
- Freeze hash seeds **0, 123**, in two independent exact-checkout jobs;
  compare within each job only, never raw medians across jobs.
- Nine alternating baseline/indexed paired timings per scenario,
  three untimed warm-ups, disabled GC during timed arms, raw
  `perf_counter_ns()`, all original timings stored (2 seeds ×
  3 scenarios × 2 arms × 9 = **108** original timings).
- Scenarios:
  1. **Warm 128 mentioned source:** baseline `prepare_mention_context`
     for all 128 mentions vs `index.prepare` with precompiled source;
     no source compiler charged, four independent repeated consumers
     are *not* mixed with this baseline.
  2. **Cold 128 mentioned source:** same 128 prepared outputs, but the
     candidate includes `compile_mention_source` once per timing round,
     baseline prepares directly. This is the **primary gate >1.05× in
     both seeded jobs**.
  3. **Cold one mention:** original direct vs compile once + one
     `index.prepare`. Preserve the regression even if the multi-mention
     results are impressive.
- Exact full output equality and original UTF-8/byte coordinates
  must be proven prior to timing. Preserve all first-use failures,
  skips, negative cases and original raw timings. Keep experimental
  source hash IDs and an independent mutation-resistant auditor.
  Only qualify source index for *opt-in batch consumers* after both
  predefined cold-batch seeded jobs exceed 1.05×, and rerun focused
  tests on the final source checkout.

## Limitations

This measures **synthetic source feature extraction cost**, not real
Swedish word-sense disambiguation accuracy, actual compound boundaries,
learned tokenization, generative bits-per-byte, pretrained model speed
or production memory and throughput. Original `PreparedMentionContext`
still copies its full token tuple for each mention, and an index for a
single mention can regress. Do not rank with EXP036 Jaccard arithmetic
or unrelated SentencePiece tokenization unless workloads are matched.
