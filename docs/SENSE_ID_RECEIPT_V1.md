# Per-occurrence receipt controls for #162

This prospective clarification exercises the [sense-ID protocol](SENSE_ID_EVALUATION_PROTOCOL.md)
with authored examples only. It cannot admit or score a publisher cohort.
Keep the protocol, inputs, producer configuration and seed budget frozen
before a confirmatory run. Do not select thresholds on test occurrences.

- Each callback sees only the sentence, the caller's target surface and an
  occurrence with sentence-relative index and offsets. Keep document
  coordinates on the outcome for auditing. Predictor state isolation beyond
  these arguments remains the caller's responsibility.
- Check every labelled sense and prediction against a supplied inventory.
  The evidence envelope records ordered occurrence references, pseudonymous
  surface and sense IDs, predictions, scores and abstentions. Hash the
  source text and codepoint interval together for occurrence identity.
  No raw sentences, document identifiers or private sense labels go in Git.
  Hashing alone does not confer anonymity or redistribution permission.
- Use deterministic authored predictions. No fitting, seed search or
  threshold selection. Score exact sense equality with abstentions counted
  as incorrect. Report the full-cohort Wilson interval, answered coverage
  and accuracy, per-sense accuracy, directed confusions for the two most
  frequent gold senses per surface and all scored threshold points.
  Break ties in the top pair by lexical ID before pseudonymization.
  Report pair agreement on adjacent non-overlapping mentions within each
  case in occurrence order. Exclude an unmatched last mention from pair
  counts only. Unanswered pairs remain visible.
- Keep the receipt and its trusted digest separate. Recompute the metrics
  without importing producer scoring functions. A successful replay checks
  consistency, without certifying source rights or a previously unseen cohort.

Held-out publication still requires approval, a verified source, an untouched
inventory disjoint from prior documents, surfaces and senses, a frozen cohort
and an independently checked receipt. No real-data run is authorized here.

Receipt generation rejects repeated document spans across the entire cohort
before the first prediction, even when target spellings differ in case.
The exploratory scorer keeps repeated observations by default. Pass
`require_unique_occurrences=True` to apply the same check there.
