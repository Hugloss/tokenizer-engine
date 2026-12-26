# EXP063 amendment proposal (from EXP064/065 evidence, pre-data)

**Status: decided 2026-12-22 — A1–A3 accepted, A4 deferred; see
`AMENDMENT_063_2026-12-22.md`, which is the operative amendment. This file
remains as the proposal record.** EXP063 permits amendments as separate
dated files before data scoring; nothing here is based on gold data (none
has been acquired or inspected). Evidence: RESULTS_064.md (420 synthetic
replicates), [original EXP065](notes/RESULTS_065.md) and its
[post-review rerun](notes/RESULTS_065_v2.md).

## A1 — Power-based feasibility reporting (recommend accept)

EXP064 discordant rates (~0.06) imply ~1,150–1,270 compound test rows to
detect 2pp at 80% power, ~510–565 for 3pp. The frozen 200-row floor
detects only ~5pp.

Proposal: keep 200 as the absolute floor, but at admission time compute the
compound test-cohort size and report the minimum detectable delta at 80%
power alongside any result; if the cohort is below ~550 rows, pre-register
the primary comparison as estimation (CI width) rather than promotion
gating, before seeing scores. No split fractions change.

## A2 — Threshold-loss diagnostic arm (recommend accept)

Count-only lexicon weights plus frozen penalties filter 2–5pp of gold-path
compounds below `unknown_score` at realistic lexicon scale (EXP064).
Without a diagnostic, EXP063 partly measures this artifact.

Proposal: add a labelled secondary arm A5-nothreshold (`unknown_score`
removed, everything else identical) reported alongside A5, plus the
coverage-ceiling decomposition in the error census. Primary arms and gates
unchanged; the diagnostic cannot promote a family.

## A3 — Derivation guard as secondary gate (recommend accept)

Derivation split is far more sensitive than simplex false-split at scale
(EXP064: 30% vs 3.4% at 20,000 stems; A5 adds ~2–3.5pp derivation split).
EXP065 shows unknown-span partials land on derivations almost exclusively.

Proposal: report derivation split/partial rate per arm as a secondary
guard with a pre-registered alert threshold (increase >5pp over A0 flags
the family for explicit owner decision), not an automatic promotion block.

## A4 — Unknown-span arm (recommend defer)

EXP065 recovery is large but the derivation cost is steep and
scale-dependent, with no transferable penalty default. Adding an
unknown-span arm to EXP063 now would multiply comparisons on a possibly
small cohort.

Proposal: defer; EXP063's error census already counts unknown-constituent
failures, which sizes the prize for a later EXP067 with its own protocol.

## Decisions for Hugo

Accept/reject A1–A4 individually. Accepted items become
`AMENDMENT_063_2026-12-22.md` in this directory, stacked on the protocol
branch; rejected items stay as this proposal record.
