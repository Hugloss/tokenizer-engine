# EXP031 — Build conservative decision/snapshot from already scanned lexical results

**Frozen before implementation/benchmark:** original repository parent
41a63b7d633f026ec01214b80daa6ed924a62552 (EXP030 merged).
The original default CompoundTokenizer, EXP027 bounded, EXP028 adaptive
ranker and EXP030 streaming ranker remain source-identical. This is
a reusable task-neutral evidence adapter and a component-only timing
experiment, not a new tokenization model.

## Repeated source traversal to eliminate

A consumer may call StreamingCompoundTokenizer.analyze_with_evidence
to obtain its exact source edge count and local bucket promotions, then
call compound_snapshot.prepare_compound to obtain a conservative
CompoundDecision and reusable compiled routing snapshot. The latter
calls decide() and scans the same original lexical source once more.

Introduce a versioned, public standard-library helper
compile_compound_snapshot_from_analyses(tokenizer, word, ranked)
that uses **only full-width already-ranked tuple analyses and immutable
tokenizer constructor metadata**. It must not invoke _edges, analyze,
decide, any trie source search or codec callbacks. For invalid or forged
lexical outputs, validate available original word and strict UTF-8 byte
roundtrip evidence and fail closed. Do not claim to attest provenance
or distinguish a maliciously forged but otherwise self-consistent rank
from a genuine one: only the trusted caller that generated the analyses
can vouch for their origin.

Refactor existing opt-in prepare_adaptive_compound to reuse this shared
helper, preserving EXACT old public result shapes/scores and no rescans.
Add prepare_streaming_compound(streaming_tokenizer, word) returning
immutable PreparedStreamingCompound, with original CompoundSnapshot and
StreamingAnalysisEvidence from **one** full-width source scan. It must
support original decision_top_k/analysis_top_k, known-word collision and
compiled_route_depths, with no global cache, model import or source
rights inference. Existing default CompoundTokenizer and prepare_compound
are unchanged.

## Before-run synthetic timing and correctness

Use only authored fictional lexicon and words. Reuse source fixtures
from experiments/lexeme_weight_reuse/benchmark.py:scenarios(), pinned
historical SHA256
7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8,
without modifying original datasets. Cohorts fixed:
sparse: first 20 original sparse unique forms;
dense: three original dense words of lengths 12, 16, 20;
Unicode: first 16 unique original Unicode forms;
unknown: first 16 unique original absent forms; empty word as
a separate degenerate correctness check, not a timed fifth cohort.
Use top_k16 for all. Skip the 600-term cold construct workload because
this experiment compares an already initialized tokenizer, not fit
or initialization and its previous regression evidence remains unchanged.

Three benchmark arms on the **same one initialized StreamingCompoundTokenizer**:
A. two-pass: analyze_with_evidence(word, top_k=16) then the original
prepare_compound(tokenizer, word); preserves complete public final
snapshot while doubling lexical source work.
B. one-pass: prepare_streaming_compound(tokenizer, word); returns the
identical snapshot and original lexical strategy/source diagnostics.
C. original one-pass snapshot only: prepare_compound(tokenizer, word)
as a functionality-limited control without source strategy metadata.
Do NOT report a one-pass gain over C as a like-for-like comparison.
Verify full exact dataclass snapshot equality and all k1/3/8/16 slices
vs the historical original analyzer, and source callback accounting:
A exactly 2*len(word) and B exactly len(word). No original Unicode,
codepoint/byte, tie, fallback or known-word abstention differences.

Timed 2 CPU affinity cores, Python3.11, hashseed0, nine deterministically
rotated 3-arm rounds per cohort (108 original individual sample timings).
Repeat each cohort 3 times (dense 2). Archive all 36 original triplets,
baseline/candidate SHA256s, full parity, source edge count and actual
callback counts (not estimated from a source comment), negative controls
and original per-round times. Primary criterion >=1.05× two-pass/one-pass
with all public results exact and callback count halved on each
nonempty case. Report when no such gain occurs; no default promotion
without real-world validation.

Run the shared-helper and both prepared-adapter tests on exact checkout
under two hash seeds and two CPU cores; no Torch dependency. Retain all
benchmark failures and original receipts, independent auditor and
mutation tests. Remove temporary GitHub Actions workflow after qualification.

## Boundaries

Component costs are NOT production inference, real Swedish gold
segmentation, classification, autoregressive bits per byte or
learned semantic WSD accuracy. A caller relying on an external
forged tuple cannot infer its lexical provenance from structural validation.
