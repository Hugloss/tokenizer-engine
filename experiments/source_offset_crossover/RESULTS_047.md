# EXP047 — Short-to-long constructor crossover without changing production

**Decision:** first completed original exact-checkout run passed **16/16**
frozen no-regression and long-source performance gates. The public
`ContextDocument.from_text` is **unchanged on this research branch**.
The result supports a **separate, reviewed production patch**, not an
automatic default replacement. The 8 cohorts were authored after EXP040,
not drawn from that benchmark's four source strings.

[Protocol](PROTOCOL_047.md) →
[original two-seed run #49386109693](https://github.com/Hugloss/tokenizer-engine/actions/runs/49386109693) →
[all original raw receipts](receipt_047.json) →
[independent raw-timing/source auditor](audit.py).

## Preregistered complete-constructor work

Both arms construct one **complete, independent source document per call**:
strict UTF-8 input validation, original SHA256, all word spans, complete
codepoint-to-byte offsets, word-start and casefold surface maps. The
original `ContextDocument.from_text` uses each character's UTF-8
encoding length; the EXP040 `from_ordinal_widths` uses `ord(char)`
and a local accumulated UTF-8 width. The original source SHA and every
document field and public mention answer match.

A full timed loop **repeats** the constructor by exactly the same count
on both arms, reducing timer-resolution noise on very small inputs.
Median milliseconds below are therefore **whole-loop totals, not the
latency of one constructor invocation**. Do not compare absolute totals
across different-length classes.

| Independently authored class | Codepoints | Calls per paired arm | Seed 0 full-loop baseline / candidate | Seed 123 |
| --- | ---: | ---: | ---: | ---: |
| Empty | 0 | 4,000 | **1.0177×** | **1.0014×** |
| Single ASCII word | 1 | 4,000 | **1.0070×** | **1.0177×** |
| Short Swedish | 27 | 800 | **1.0745×** | **1.0685×** |
| Short multibyte | 17 | 800 | **1.0680×** | **1.0741×** |
| Medium ASCII | 376 | 150 | **1.1262×** | **1.1023×** |
| Medium Unicode | 690 | 150 | **1.1244×** | **1.1355×** |
| Long ASCII | 14,960 | 10 | **1.1167×** | **1.1143×** |
| Long mixed | 11,700 | 10 | **1.1239×** | **1.1004×** |

### Frozen admission decision

- Short/empty: at least **0.97×**, **8/8** seed×class cells passed.
- Medium: at least **1.00×**, **4/4** cells passed.
- Long: strictly **>1.05×**, **4/4** cells passed.
- Complete public source output parity: **all 8 source classes passed**
  per seed, with separate independent UTF-8 char-encoding checks.

The minimum ratio is **1.0014×** (empty, hash seed 123); that is
approximately neutral, not meaningful evidence of a universal speed
improvement. The maximum is **1.1355×** (medium mixed, seed 123).
No original source case or underperforming seed was discarded.

The original complete run used CPython **3.11.18** on **exactly two CPU
cores [0,1]**, independent `PYTHONHASHSEED=0` and `123`, nine
interleaved two-arm paired rounds per class and three untimed warm-ups.
Original checkout `5dff2538631065914327836785c78a946e50de60`.
All **288 original nanosecond timing observations** are archived with
source and text SHA256, codepoint/word/repeat counts, and job identities.
The independent auditor does not import the benchmark and rejects
altered original values even if the altered receipt recomputes its own
new hash.

### Chronology of the initial test-control failure

[The first EXP047 workflow #49386005054](https://github.com/Hugloss/tokenizer-engine/actions/runs/49386005054)
**failed before benchmark timing** because invalid-surrogate test
strings were incorrectly written as printable backslash escapes. This
was a test fixture error: the old and experimental constructors both
accepted those valid printable strings. The test was corrected to pass
**actual invalid Unicode scalars**, with no changes to the protocol,
eight timed source cases, ranking, thresholds, or benchmark code.
The next completed exact-checkout workflow was the first qualified
timed run. Do not count the failed test-control workflow as an
algorithmic negative result or as an original timing trial.

## Why this matters and what remains uncertain

EXP040 established large authored-source wins of 1.0753–1.1640×.
EXP047 separately finds **no >3% short-input regression under its
specified repeated-construction controls**, while medium and long
sources still show benefits. This reduces the adoption risk for a
simple ordinal-width default loop.

However, repeated construction of the **same immutable source** in one
timed round warms interpreter/OS caches. This is not a true
cold-new-input evaluation, and tiny time differences are susceptible to
noise and Python version changes. Only one hosted two-core Python 3.11
platform, eight synthetic source classes, no memory profiling and no
real Swedish text distribution were tested.

No model accuracy, word-sense disambiguation, compound segmentation
quality, token savings, learned tokenizer bits-per-byte, generative
LLM latency or vLLM throughput claims follow. A production patch must
make **only** the coordinate-offset loop change, add an independent
legacy-encoding reference to catch correlated mistakes, retain the
original error behavior, and rerun full contextual compatibility on
the actual merged main. Preserve these source-only receipts as frozen
research evidence without rerunning the benchmark post-promotion.
