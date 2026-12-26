# Shared experiment receipt format (G1)

One envelope for new experiments, generalized from EXP063/EXP064.
Validator and canonical hashing in `experiments/receipt.py`; tests in
`experiments/test_receipt.py`. Legacy receipts (`EXP063-mock-v2/v3/v4`,
EXP064 JSONL + summary) remain readable as-is and are not rewritten.

The separate `EXP063-mock-v4` dry run reports no minimum detectable
delta when the assumed discordance cannot support one. An override
needs at least one compound test row. The `A5_threshold_census` block
partitions A5 compound errors by whether removing the threshold recovers
the top prediction, the original top eight already included the answer,
only the diagnostic top eight included it, or neither top eight included
it. These observations cannot establish absence from the full lattice.

## Required envelope

- `format`: `tokenizer-experiment-receipt/1`
- `experiment`: experiment id (e.g. `EXP063`)
- `status`: `scored`, `negative_result`, `inconclusive`, `blocked`,
  `underpowered_not_scored` or `failed`. Negative, blocked and
  underpowered outcomes are results and get receipts too.
- `evidence_class`: `authored`, `synthetic`, `gold` or `downstream`.
  Authored/synthetic receipts are never promotion-eligible; the
  validator enforces this.
- `promotion_eligible`: boolean; only a scored gold/downstream
  receipt may set it, and passing still only makes a candidate for a
  separate default-change decision.
- `protocol`: `{ref, sha256?}` — the frozen protocol/amendment the run
  executed, hashed where practical.
- `code`: `{commit, python}` — exact code state and interpreter.
- `budget`: `{cores, threads}` — comparable runs use 2/2; deviations
  are recorded, not hidden.
- `arms`: per-arm configurations and metrics. Losing arms are kept.
- `guard_metrics`: the pre-registered guards (e.g. simplex false-split
  increase, derivation alert), reported whether or not they fired.
  Explain an empty object in a nonempty notes string.
- `created_utc`: ISO 8601 UTC timestamp with seconds ending in `Z`.
- `data` (required for gold): `{source_id, sha256}` pinning the
  admitted original; receipts and hashes only, never publisher rows.
  Per-row predictions reference surface hashes where redistribution is
  restricted.

Optional blocks (`seeds`, `splits`, `feasibility`, `predictions`,
`notes`, experiment-specific decompositions) ride along unvalidated
beyond JSON shape; the envelope above is the contract consumers and
auditors rely on. `receipt_sha256` over canonical JSON identifies a
receipt exactly.
