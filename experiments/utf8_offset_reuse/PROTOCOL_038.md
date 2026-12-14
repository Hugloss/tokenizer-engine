# EXP038 — Reuse already validated UTF-8 bytes for document coordinates

**Frozen before implementation, benchmark timing and receipt inspection.**
Base `Hugloss/tokenizer-engine` `main`
`91a61626f8bedec8141663eba5aa41812d17b6a2`.

## Question and exact source

`ContextDocument.from_text` already validates/encodes the source to
UTF-8 `raw` for `sha256`, then calls `char.encode("utf-8")` for
**every codepoint** to build `byte_offsets`. It also calls the public
`word_spans(text)` helper, which independently repeats UTF-8
validation. These are redundant derivations from the same unchanged
original source.

Measure three **source-identical** ways to construct complete
`ContextDocument` instances:

- **A, existing public default:** original `ContextDocument.from_text`.
- **B, byte-lead candidate:** reuse `raw` and derive byte offsets from
  positions where `byte & 0xC0 != 0x80` (noncontinuation byte in
  **already validated** UTF-8), but keep public `word_spans(text)`.
- **C, byte-lead + single-validation candidate:** reuse the same
  `raw` byte leads and run the original Unicode `re.finditer(r"\w+")`
  *without repeating the already-completed UTF-8 validation* inside
  `word_spans`. Still produces the identical original TextSpan tuple
  and indexed source records; no normalization or deduplication.

The source-only experiment candidate must be separate from active
library code until qualified. Any promotion must add an internal
`_word_spans_validated` helper so both callers reuse one implementation
rather than duplicate regex code; public `word_spans(text)` retains
its original validation and error semantics. No new public default
settings, global cache, model dependencies, or encoded text rewrites.

## Frozen correctness contract

Exactly equal source text, SHA256 hex, complete word TextSpan values,
**all** codepoint-to-byte offsets including final endpoint,
`word_start_index`, `surface_index` and public `mentions(surface)`
for A/B/C on every input. Cover byte-boundary math for every original
codepoint independently using UTF-8 prefix lengths (not just checksum).
All surfaces retain original Unicode and casefold indexing.

Include unit controls with empty string, pure ASCII, Swedish accents,
combining marks, non-BMP emoji, NUL, Cyrillic, CJK, `ß`, partial
annotations, empty document and rejected invalid scalar
(surrogate-containing) strings and non-string inputs. No regex or Unicode
semantic changes are allowed.

## Frozen representative source workloads

Create exactly **four** authored static source strings in Python, each
repeated deterministic text, roughly 10,000–20,000 Unicode codepoints:

1. `ascii`: repeated Latin ASCII word clauses and punctuation.
2. `swedish`: repeated Swedish accents and longer compound-like words.
3. `multibyte`: repeated emoji, non-BMP, CJK, NUL and Cyrillic tokens.
4. `mixed`: repeated `Straße`/casefold, Swedish, emoji, ASCII,
   punctuation and a combining sequence.

Each full source is built **outside timed sections**; source-text
SHA256, fixture code SHA256 and complete original outputs are recorded.

## Performance and admission

- Exactly **2 allowed CPU cores**, pinned using
  `sched_setaffinity`, stop on unsupported environment.
- Python 3.11, two independent checkout jobs with hash seeds **0,123**.
- 9 **rotated A/B/C triplet** timed rounds **per case**, 3 untimed
  warm-ups, GC off only during timed calls, original
  `perf_counter_ns()` timings, no dropped observations: 2 × 4
  × 3 × 9 = **216 raw timing values**.
- Report median milliseconds, A/B, A/C, B/C ratios for each case and
  seed; compare only within original paired jobs.
- **Primary gate:** C/A speedup **>1.05× on all four source classes
  in both independent jobs**. If any case is <1.05×, do not change
  default source construction; preserve positive/negative evidence.
  It is okay to leave C as an experimental opt-in for future study.
- Exact structural parity across every case/seed is required before
  timing. Audit raw timings, case/seed identities, source checkout
  hashes, original UTF-8 digest, expected medians and corruption
  controls independently. Never mix EXP038 numbers with prior EXP037
  source-preparation or EXP036 compiled-comparison workloads.

## Interpretation boundaries

This measures standard-library Python **source document construction**,
not real Swedish word senses, morphology, model tokenization, LM
cross-entropy, vLLM throughput or downstream task accuracy.
The source is still scanned/decoded as necessary for regex lexical
extraction and exact byte-offset construction, and no "single pass
total" claim is made. CPU-core limits, source classes and exact receipt
origins must accompany any component leaderboard entry.
