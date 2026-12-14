# EXP038 — Reuse already validated UTF-8 bytes for source construction

**Final result: no default promotion.** The preregistered C/A gate
(**>1.05× on every one of four text classes under both hash seeds**)
failed for the original multibyte-heavy fixture. The original
`ContextDocument.from_text`, public `word_spans(text)` and all their
validation, word/exact-source, SHA and coordinate APIs are unchanged.
Both experimental candidates remain source-local in this study.

## Protocol, source and exact original receipts

[Frozen protocol](PROTOCOL_038.md) →
[successful two-seed run #49374561666](https://github.com/Hugloss/tokenizer-engine/actions/runs/49374561666)
→ [all original timing samples](RECEIPTS_038.json) →
[independent receipt and corruption auditor](audit.py).

The frozen exact GitHub checkout was
`bc485d6359d8bc235543b385e4a3eedec26d5a4d`.
Two independent GitHub Linux jobs used **Python 3.11.18**,
`PYTHONHASHSEED=0` and `123`, exactly **two pinned CPU cores** [0,1].
Each case has nine rotated A/B/C timing triplets, three untimed warm-ups,
GC disabled only during timed code, all original nanosecond samples
retained. Total **216 original timing observations**:
2 × 4 input classes × 3 candidate arms × 9 rounds. No outlier removal,
substitution or across-job pooling.

The four source strings are authored fictional test clauses without
publisher data. The `text`, `words`, SHA256 digest, **all original
codepoint-to-byte offsets**, `word_start_index`, `surface_index`,
casefolded mention behavior, empty text, combining marks, non-BMP
Unicode, NUL, Cyrillic/CJK and invalid source error handling were
checked against the existing public implementation before timing.
Experimental C does **not** disable UTF-8 validation: it reuses the
already successful strict `_utf8(text)` result.

## Frozen candidate arms

- **A — original:** `ContextDocument.from_text` encodes once to get raw,
  re-encodes each codepoint to build offsets, and public
  `word_spans(text)` performs another source-validation encode.
- **B — byte leads:** reuse original strictly validated `raw`
  and record offsets at noncontinuation byte positions; preserve
  public `word_spans(text)` validation unchanged.
- **C — byte leads + one validation:** same exact offsets but skip the
  *redundant* second UTF-8 validation inside the already-trusted
  internal word scanner. Original regex and word/index values unchanged.
  This was a **source-only candidate**, never applied to the library.

## Observed end-to-end ContextDocument construction medians

| Source type | Seed | A: original ms | B: byte-lead ms | C: once-validated ms | A/C |
| --- | --- | ---: | ---: | ---: | ---: |
| ASCII | 0 | 7.797805 | 7.247829 | **7.188658** | **1.0847×** |
| ASCII | 123 | 5.947187 | **5.398934** | 5.466896 | **1.0879×** |
| Swedish | 0 | 4.971970 | **4.491104** | 4.500401 | **1.1048×** |
| Swedish | 123 | 3.717971 | 3.345452 | **3.319593** | **1.1200×** |
| Mixed | 0 | 5.845766 | 5.376963 | **5.339373** | **1.0948×** |
| Mixed | 123 | 4.323580 | 3.993855 | **3.953525** | **1.0936×** |
| **Multibyte-heavy** | **0** | 4.622602 | 4.471396 | **4.437492** | **1.0417× — failed gate** |
| **Multibyte-heavy** | **123** | 3.383268 | 3.280014 | **3.243829** | **1.0430× — failed gate** |

The 27,040-codepoint ASCII source contains 4,940 word spans; Swedish
22,990 codepoints/2,470 words; multibyte-heavy 13,860/2,420; mixed
21,390/3,220. Original complete source checksums and all 216 timing
values are in the exact-checkout archived JSON. Both runs show some
end-to-end improvement in all four cases, but **positive is not
equivalent to passing the frozen threshold**. The C candidate failed
for multibyte in **both** independent jobs; B did not repair that
failure. No narrower posthoc acceptance rule is introduced.

These are isolated **Python document constructor** timings.
Original source creation validates UTF-8 multiple times, and reuse of
the original `raw` can avoid redundant work, but not every workload
pays enough to justify a uniform default change. Memory and total LM
inference were not measured. The original WSD006 real-Swedish negative
statistical evidence remains a separate, unchanged result.

## What to explore next (new study, not posthoc EXP038 tuning)

An `ord(char)` width calculation could avoid scanning UTF-8
continuation bytes repeatedly for emoji-heavy cases, at the cost of
a Python codepoint loop. It has **not** been benchmarked here and
must be separately preregistered before being considered for any
default. Other alternatives include source-class-aware selection, but
that carries classification overhead and a larger correctness surface.
No speculative speedup is claimed.
