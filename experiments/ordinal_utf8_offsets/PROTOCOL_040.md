# EXP040 — Ordinal UTF-8 width arithmetic for original source coordinates

**Administrative renumbering:** This protocol was first committed under EXP039 at `0319086813a233c0ac87e6c833a136660a89bf1c`, before discovery that independent concurrent PR #56 already reserved EXP039. Only the study identifier and filename changed here; fixtures, metrics, thresholds, and code plan are identical. The initial local Python 3.13 pilot remains disclosed.\n\n**Predeclared for the first exact-checkout Python 3.11 two-core qualification.** Parent: `3af075605244a93d1dfdce8e7aab855af235bef9` (merged EXP038). Prototype arithmetic was explored separately under Python 3.13 before this repository protocol was committed; those noisy exploratory observations are **not** controlled evidence and must never be treated as a blind preregistration. The original source constructor and EXP038 artifacts remain untouched.

## Question

EXP038's UTF-8 lead-byte scanner reduced repeated codepoint encoding but its full constructor performance gate failed on multibyte-heavy text. Would calculating the exact UTF-8 length with `ord(char)` and accumulating a local byte counter reduce the per-character overhead enough to qualify on **all** source classes?

Compare exactly two complete, equivalent constructor operations:

- A: unmodified public `ContextDocument.from_text`.
- B: experiment-only ordinal-width `from_ordinal_widths(text)`. Strict `_utf8(text)` validation, original `word_spans(text)` call and original SHA256, word, casefold, index and mapping proxy assembly are unchanged. Only the offset loop changes to `byte_pos += (1 if cp < 128 else 2 if cp < 2048 else 3 if cp < 65536 else 4)`.

B deliberately retains the original second source validation, unlike EXP038 candidate C: this experiment isolates the offset arithmetic rather than silently mixing two optimizations. No production API or default mutation unless independently qualified.

## Fixed source cohorts and correctness

Reuse the **exact** four authored text strings from EXP038 `fixed_cases()`: ASCII, Swedish, multibyte-heavy, mixed. This provides a fair source-controlled comparison with the prior study but is not an independent natural-language holdout. Include independent controls for empty source, all UTF-8 widths, codepoint boundary transitions U+007F/U+0080/U+07FF/U+0800/U+FFFF/U+10000/U+10FFFF, combining marks, emoji, CJK, NUL, sharp-s casefold, invalid lone-surrogate and non-string inputs.

Before any timing, demand byte-exact parity of all exported `ContextDocument` fields: SHA256, word TextSpans, **complete** byte offsets, start-index, surface-index, and exact mentions. Check every byte boundary by a separate UTF-8 encode reference. No invalid-scalar acceptance.

## Timing protocol

- Linux runner, **exactly 2 pinned CPU cores** using `sched_setaffinity`. Hard error if unsupported.
- Python 3.11, independent `PYTHONHASHSEED=0` and `123` jobs.
- Source text and callable assembly outside timed sections. Three untimed warm-ups per arm and cohort.
- Exactly 9 paired rounds per cohort, alternating A/B then B/A, GC disabled only during timed invocations. Record **all 144 original timing observations**: 2 seeds × 4 cohorts × 2 arms × 9.
- Report median milliseconds, old/new ratio per cohort and seed. Never remove outliers, mix hash seeds, or treat a microbenchmark as full model latency.
- **Frozen primary gate:** B must be **strictly faster than 1.05×** over A in all eight cohort×seed cells, with zero correctness mismatches. A single failure means **no default promotion**; preserve the complete negative result.
- Record exact source-path SHA256, source fixture SHA256, output digests, commit, job identifiers, Python versions and paired raw nanoseconds. An independent auditor must recompute medians, check source/fixture/job identity and reject corrupted raw timing observations.

## Scope

This is full Python `ContextDocument` construction (not an isolated offset-loop timing), not real Swedish sense accuracy, morphology, tokenizer token savings, learned BPE/Unigram quality, causal LM loss, throughput, or inference memory. Preserve previous experiment implementations and receipts unchanged. No recurring expensive GitHub Actions workflow after qualification.
