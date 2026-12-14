# EXP047 — Does ordinal UTF-8 width arithmetic generalize to short source documents?

**Frozen before EXP047 code, fixture values, and timing.** Parent main
`a05a8da2d66534fed8e631b0f928aacabd2c1f42`, including independently
merged EXP040 component experiment. EXP046 is concurrently reserved by
unrelated PR #64; this study uses the new unambiguous EXP047 identifier.
EXP040's original two-core positive large-source receipts remain immutable.

## Question and exact benchmark operations

EXP040's experimental ordinal codepoint-width arithmetic improved
construction on four authored documents of 13,860–27,040 codepoints.
That evidence alone cannot justify changing the default constructor
for empty strings and normal short contextual sentences.

Benchmark **identical full document work**:
- **A, existing original:** unchanged `ContextDocument.from_text(text)`.
- **B, isolated EXP040 candidate:** unchanged experiment-local
  `from_ordinal_widths(text)`; it keeps exact strict validation,
  original regex and index construction.

No production default change, source classifier, Unicode normalization
or second text traversal may be added in this experiment.

## Independently authored eight source classes

Freeze this exact taxonomy before timing; the benchmark implementation
must implement each fixed case without importing EXP038's original
`fixed_cases`:

| Class | Text construction | Timed full-constructor calls per arm/round | Gate |
| --- | --- | ---: | --- |
| `empty` | Empty original text | 4,000 | >=0.97× |
| `single_ascii` | One ASCII word (`a`) | 4,000 | >=0.97× |
| `short_swedish` | One short fictional Swedish sentence | 800 | >=0.97× |
| `short_multibyte` | One short fictional emoji/CJK/Cyrillic sentence | 800 | >=0.97× |
| `medium_ascii` | Eight repetitions of one independently authored ASCII sentence | 150 | >=1.00× |
| `medium_mixed` | Fifteen repetitions of one independent Swedish/emoji/CJK sentence | 150 | >=1.00× |
| `long_ascii` | 220 repetitions of a new ASCII clause | 10 | >1.05× |
| `long_mixed` | 180 repetitions of a new Swedish/emoji/CJK clause | 10 | >1.05× |

All fixture strings are new and fictional. Exact source SHA256s,
codepoint lengths, word counts, source hashes and every byte-boundary
offset must be retained. Require short <=128, medium >128 and <=2048,
long >4096 codepoints; fail preflight otherwise. The repeated timing
calls amortize timer overhead **equally** for both methods; these are
amortized per-call constructor workloads, not latency of one API call.

## Exact parity and standalone errors

Before any timing require equality of full original `source_record`,
SHA256, complete word spans, complete source byte offsets, start-index,
casefolded surface index and `mentions(surface)` for source terms.
Independently verify every byte position via
`len(text[:i].encode("utf-8"))` conceptually, implemented as a running
sum of independent `len(char.encode(...))` values. Include empty,
single ASCII, accented Swedish, Cyrillic/CJK, emoji/non-BMP,
combining marks, NUL, U+007F/U+0080/U+07FF/U+0800/U+FFFF/U+10000
boundaries, invalid lone-surrogate and non-string exception controls.

## Original runtime qualification

- Python 3.11, **exactly two** pinned Linux CPU cores; hard error if not.
- Independently seeded `PYTHONHASHSEED=0` and `123` exact GitHub checkout
  jobs; no pooled cross-seed timings.
- Three untimed repetitions per arm/case and exactly **nine** paired
  timing rounds with alternating A→B/B→A, `perf_counter_ns()`, GC
  disabled only inside timed calls, all original observations retained.
- Total `2 seeds × 8 cohorts × 2 arms × 9 rounds = 288` original
  full-loop nanosecond observations.
- Candidate must pass **ALL** gates independently in both seeds:
  >1.05× on both long sources, >=1.00× both medium sources and
  >=0.97× on all four short/empty cases, with complete output
  equality. A single failure means **do not promote the default**.
  Do not lower thresholds posthoc or discard adverse cases.
- Source/fixture/receipt SHA256, exact checkout commit, Python version,
  job identity and CPU pair retained. Independent auditor recomputes
  all raw medians, ratios and source classifications, and rejects
  corrupted original timings including a forged new checksum.
- Compare only equal work, cold constructor allocation per call
  within each complete-loop iteration. No claimed process RSS,
  end-to-end parsing speed or language-model quality.

## Scope and next decision

Even a pass here would authorize only a separately reviewed small
production offset-loop patch, never a new trained/generative tokenizer
or proof of real Swedish sense selection. A fail stays a documented
negative result and EXP040's large-source positive evidence remains
valid. Do not mix EXP040/EXP047 timing values, alter frozen older
receipts or enable global hidden caches.
