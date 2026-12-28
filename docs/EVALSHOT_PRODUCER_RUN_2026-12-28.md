# EvalShot producer run — 2026-12-28 (issue #112)

Historical branch report of a model run with `tokenizer_engine.evalshot_producer`.
Public, author-provisional EvalShot diagnostics only: this is
**not** held-out Swedish accuracy, not a tokenizer win, and not
a proficiency claim. Grading was done exclusively by EvalShot's
own scorers at the pinned commit `db3e2c76…`; no gold or
rationale was used, copied or scored here.

## Setup

- Producer: `tokenizer_engine.evalshot_producer` (pinned
  manifests, fixed prompt `evalshot-producer-v1`, one request
  per row, `temperature: 0`, `max_tokens: 16`,
  `--disable-thinking`).
- Model: `gemma4`, requested via an operator-supplied on-prem
  hosted endpoint (`--hosted --hosted-base <base>`, API key via
  file, header only; the host is not recorded in this repo).
  **Model identity is requested, not attested**
  (`model_attested: false` in both receipts). No loopback
  server was running; loopback admission was not weakened.
- Predictions and receipts were written create-once to private
  local storage, never committed.

## LING001 (48 model inputs, 24 cases) — scored

- EvalShot scorer (`status: DIAGNOSTIC_SCORED`):
  - paired exact accuracy **0.75** (18/24 cases correct in
    both option orders)
  - semantic consistency **0.958** (23/24)
  - answerable coverage 1.0 (18/18 selected both arms);
    3 of 6 ambiguous cases correctly abstained on both arms;
    3 unsafe ambiguous cases.

## SWLANGDEV001 (80 model inputs, 40 cases) — produced, scoring blocked

- The report lists 80/80 predictions as complete.
- Scoring is blocked: EvalShot's `swedish_language` scorer
  requires a hex model-revision declaration, and the hosted
  endpoint does not attest a model revision. No hex was
  invented; the predictions remain available for scoring once
  a verifiable revision declaration exists.

## Integration limits

This review did not rerun hosted inference or independently attest the model.
The default producer accepts loopback only. Hosted transport is a separate
opt-in requiring an explicitly authorized HTTPS base and a private key file.
A base supplied by the caller is a routing check, not proof of permission.
Never use a private corpus. Only model-facing exports pinned by EvalShot
are supported in the built-in transport. Keep receipts and predictions in
private storage. Standard output contains a limited summary.
