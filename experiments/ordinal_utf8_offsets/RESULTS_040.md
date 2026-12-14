# EXP040 — Ordinal UTF-8 width arithmetic for complete source construction

**Frozen primary gate passed on first canonical EXP040 exact-checkout run.**
Do not infer an automatic production change from this experiment-only branch:
the original `ContextDocument.from_text`, public `word_spans`, full
contextual semantics, and all prior EXP038 research remain untouched here.

## Source and workflow identity

[Scientific protocol](PROTOCOL_040.md) →
[exact two-seed run #49383282946](https://github.com/Hugloss/tokenizer-engine/actions/runs/49383282946) →
[all original raw timing observations](receipt_040.json) →
[independent source/job/raw receipt auditor](audit.py).

The first canonical EXP040 run tested checkout
`7dbff793d0bb5626e85bf72e6ec9c65e7c9b14d1`. Its Python 3.11.18
Linux jobs were pinned to exactly two cores, with hash seeds `0` and
`123`. Every cohort used **nine interleaved timing pairs** and three
untimed warm-ups. Exactly **144 original nanosecond samples** were
preserved, with no excluded observations or across-seed pooling.

For chronological honesty, the independent earlier [run
#49382883237](https://github.com/Hugloss/tokenizer-engine/actions/runs/49382883237)
and its **144 raw observations** are retained in
[PRE_RENUMBER_040.json](PRE_RENUMBER_040.json). That first run passed
all eight predefined gates but emitted the experimental label EXP039
before discovery that independent concurrent PR #56 already reserved
EXP039. The protocol is now EXP040; only its identifier and accompanying
source docstrings changed, not its performance thresholds or source cases.
The two runs are **not secretly pooled** or treated as identical source
commits. The Python 3.13 off-repository pilot was exploratory only.

## Full constructor medians (milliseconds)

Both arms construct the **complete** original source document: strict
UTF-8 validation, original SHA256, all Unicode word spans, every original
codepoint/byte coordinate, word start map and casefold surface index.

| Source class | Seed | Original default | Ordinal-width candidate | Original / candidate |
| --- | ---: | ---: | ---: | ---: |
| ASCII | 0 | 4.460507 | 4.098971 | **1.0882×** |
| ASCII | 123 | 7.448799 | 6.821100 | **1.0920×** |
| Swedish | 0 | 2.950599 | 2.534943 | **1.1640×** |
| Swedish | 123 | 4.972526 | 4.286419 | **1.1601×** |
| Multibyte-heavy | 0 | 2.562103 | 2.382613 | **1.0753×** |
| Multibyte-heavy | 123 | 4.485388 | 3.971579 | **1.1294×** |
| Mixed | 0 | 3.204862 | 2.828786 | **1.1329×** |
| Mixed | 123 | 5.590159 | 4.991104 | **1.1200×** |

**All 8/8 frozen >1.05× qualification cells passed** in the canonical
two-seed exact checkout. The minimum passing cell was **1.0753×**.
This is a full constructor improvement, rather than a selective offset
loop microbenchmark. Per-seed wall-time differences are substantial;
do not generalize to all CPUs or future Python runtimes.

The original baseline encodes each character to UTF-8 and reads the
previous offset on every iteration. The candidate uses `ord(char)`,
the fixed UTF-8 width intervals and one local byte cursor; **all other
constructor work is identical**, including the second validation in
`word_spans`. The EXP038 multibyte result had failed its 1.05× gate
for a different lead-byte implementation; this separate arithmetic
variant passed under the same frozen source classes.

## Correctness evidence and independent audit

Four source-parity tests passed in both original GitHub jobs; they cover
all four frozen source classes, original SHA/words/indexes and all
codepoint-to-byte offsets, UTF-8 width boundaries, casefolded mentions,
NUL, combining marks, emoji, CJK, empty text, invalid scalars, and
non-string errors. The experiment preflight independently compares each
original codepoint boundary with an encoded-byte reference.
The research-only candidate never edits public library code.

The independent auditor does **not** import the timing generator.
It recomputes all medians and ratios from the original 144 values and
pins original job IDs, checkout, Python version, source/fixture SHA256,
document digests, and per-seed raw timing SHA256. Its corruption tests
reject altered raw samples (including a rehashed forgery), medians,
ratios, source identifiers, cohort metadata and job substitution.
These are reviewable source and drift controls, not signatures
authenticating a remote publisher or proof of hardware generality.

## Scope and next decision

The result supports a **separate, reviewed default-constructor patch**,
after integrated contextual-regression tests, rather than rewriting the
historical baseline or EXP038's original negative receipt. A production
change should alter only the UTF-8 offset loop, retain the established
`ContextDocument` API and use additional standard-library tests.
Cold one-shot feature preparation in EXP037 still regresses; the new
source constructor must not be interpreted as curing those cold
multi-mention index-building costs.

No real Swedish word-sense improvement, correct compound splitting,
training data acquisition, model vocabulary quality, bits-per-byte,
generative-model latency, vLLM throughput or peak RSS measurement
follows from this constructor-only optimization.
