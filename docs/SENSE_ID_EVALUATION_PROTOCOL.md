# Per-occurrence sense-ID evaluation protocol (issue #162)

**Status: PRE-REGISTERED, NOT RUN.** No cohort has been scored
under this protocol. The only real-sense result to date is the
SweWiC binary same/different evaluation (569/999, same-sense
recall 109/500), whose test set has been repeatedly viewed and
which never evaluated sense-ID assignment. Nothing below may be
reported as a result until the admission gates in §1 are met.

## 1. Data admission (gates, all required before any scoring)

1. A cohort whose sense-ID labels are **untouched by prior
   development**: no overlap (by source document, surface form or
   sense inventory) with any cohort used to design, tune or
   threshold the producer under test. SweWiC's repeatedly viewed
   test set does not qualify.
2. Source identity, edition, rights evidence and artifact digest
   recorded through the data-index / data-acquisition workflow
   (this repository owns no source list or rights register).
   Rights-gated inspection stays with the data owner; this
   protocol runs only on admitted, hash-pinned originals.
3. The cohort, producer configuration fingerprint and this
   protocol version are frozen (committed) **before** the first
   scored run. Any change after scoring starts a new protocol
   revision; earlier exploratory runs stay labelled exploratory.

## 2. Unit of evaluation

- **One occurrence, one decision.** Mentions are enumerated with
  `tokenizer_engine.occurrences.find_occurrences` (D7): each
  occurrence has its own exact codepoint/byte span and sentence
  context; no evidence, score or sense decision is shared or
  merged across occurrences of the same surface in one text.
- The prediction is a **sense ID** from the caller-supplied
  `SenseLexicon` (or an abstention), not a binary same/different
  judgement and not a free-text gloss. Binary same/different
  agreement is a derived diagnostic only, never the headline
  metric.
- The producer may use only the occurrence's local context and
  caller-supplied lexicon/evidence; gold sense IDs, rationales
  and cohort-level statistics are excluded from inputs.

## 3. Metrics (pre-registered, no post-hoc selection)

- **Primary:** per-occurrence sense-ID accuracy on the full
  cohort, with a Wilson 95% interval.
- **Abstention curve (D8):** `tokenizer_engine.abstention
  .coverage_curve` over the scored cohort, reporting coverage
  vs covered accuracy at every distinct threshold. Thresholds
  for any reported operating point are selected on a separate
  development cohort only (`select_threshold`); the test cohort
  is never used to choose a threshold.
- **Secondary (reported, not gated):** per-sense accuracy,
  confusion between the two most frequent senses per surface,
  and binary same/different agreement derived from sense-ID
  predictions. None of these may substitute for the primary
  metric.
- Every scored run emits a receipt (shared experiment receipt
  format, G1) recording: cohort identity + digest, protocol
  version, producer config fingerprint, seed budget, loss /
  scoring function, per-occurrence predictions (hashes of
  source spans, not source text), and the full abstention
  curve. Negative results are published with the same
  completeness as positive ones.

## 4. What this protocol does not claim

- No Swedish generalization claim from authored fixtures, and
  no sense-ID accuracy claim from binary same/different scores.
- Abstention coverage is a trade-off, not calibrated
  confidence; scores are ranks, not probabilities, unless a
  calibration receipt is separately admitted.
- A passing run qualifies this producer on this cohort only;
  it does not promote a default, a tokenizer, or a model.

## 5. Open blockers

- Admitted untouched sense-ID cohort (data owner).
- Independent auditor for the receipt (no shared scoring
  helpers between producer and auditor).


## Implementation notes

Pass the frozen mapping from surface forms to allowed IDs as `inventory`.
The scorer rejects unlisted gold and predictions. Calls without this mapping
are exploratory and report `inventory_checked=False`. Threshold coverage
uses all occurrences, including prior abstentions. Confusion between the
two most frequent senses is counted separately per input surface, breaking
frequency ties by lexical ID. The harness returns in-memory measurements.
Receipt publication and independent qualification are still outstanding.
