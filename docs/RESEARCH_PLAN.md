# Research plan — toward a defensible Swedish tokenizer claim

Status 2026-12-27. This plan supersedes the phase list in
`REMAINING_WORK_PLAN.md` (all six phases done). It states what
"done" means for each workstream. Items marked **BLOCKED** need
an external decision or admission; they are not silently
dropped, and no fixture result may be reported as meeting them.

## Definition of done — "a great Swedish tokenizer"

The claim is earned only when **all** of the following hold:

1. **Gold segmentation**: a frozen protocol, admitted gold, and
   a model beating the best non-teacher baseline on a *fresh*
   held-out cohort (not the cohort used to select variants),
   with paired CIs excluding zero.
2. **Teacher comparison (H1)**: teacher-assisted vs no-teacher
   on strict root-disjoint, with teacher admitted and pinned.
3. **Causal suitability**: a causal architecture with a
   future-mask property test (output at position *i* provably
   independent of later inputs).
4. **Downstream evidence**: at least one downstream task
   (segmentation → task accuracy/log loss) reported separately
   from boundary metrics.
5. **No defaults changed** without a passing promotion gate and
   a separate default-change decision.

Current state: (1) partially met on the *used* cohort only
(supervised logistic F1 0.8321 recombination / 0.5936
root-disjoint); (2) blocked; (3) not done; (4) not done;
(5) held (0 of 89 studies promoted).

## Workstreams

### W1 — Causal encoder (done 2026-12-27)

`CausalResidualSequenceEncoder` added with a future-mask
property test (changing future valid tokens never changes
earlier positions; the noncausal encoder fails the same
property). DoD met.

### W2 — EXP067 guard v2 (done 2026-12-27: negative)

Span-length and suffix-shape rules tested on fixtures
(`notes/RESULTS_067_GATE_V2_FIXTURES.md`); none meets the DoD
(≥50% derivation-partial reduction at ≤2pp target cost).
Gate line closed; unknown spans stay opt-in, default off.

### W3 — Fresh held-out confirmation (frozen, gated on permission)

- Protocol (`PROTOCOL_008_FRESH_HELDOUT.md`) and permission-
  gated runner built 2026-12-27; the runner refuses to run
  without a `--permission-record`. The CoDeRooMor approval is
  limited to EXP063 evaluation, so a separate use permission
  and receipt check from the owner / `data-acquisition` is
  still required before any gold row is read.
- **DoD**: written permission record + one run on the fresh
  cohort (new salt, untouched by variant selection).

### W4 — Teacher comparison H1 (BLOCKED: admission)

- Sparv SALDO (TOK-D014) and SALDO morphology (TOK-D002) are
  stage-2 `resolve-selection` in `data-index`.
- **DoD**: admitted, pinned teacher + frozen implementation
  commit, then one strict root-disjoint comparison.

### W5 — Downstream evidence (BLOCKED: depends on W1/W3/W4)

- A task whose input is segmentation output, reported
  separately from boundary F1.
- **DoD**: preregistered task, frozen split, paired results
  with a no-segmentation control.

## Execution order

W1 and W2 now (offline). W3–W5 stop at their gates and are
reported as blocked, with the exact external action needed.
