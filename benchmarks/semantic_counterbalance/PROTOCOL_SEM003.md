# SEM003 — Public-only local vLLM paired SEM002 meaning evaluation

## Frozen protocol before implementation — 2026-12-15

Start from public `Hugloss/tokenizer-engine` main commit `d6ff13873e15582903e0d36a3a0552549609283b`.
SEM002's original 36 first-party Swedish public meaning choices, both
A/B presentations, complete provenance and paired scorer were merged in
PR #90, at merge commit `7a021080fd619df06ec377b8e8629cbf6d3a11c6`.
The original SEM001 JSONL gold SHA256 remains
`51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689`.

## Objective

Turn the existing **offline** SEM002 paired public semantic evaluation
into a bounded local **execution workflow** for a user-operated vLLM
OpenAI-compatible `/v1/chat/completions` server. The assistant itself
cannot connect to the user's local H100, so this study verifies the
runner's source/HTTP/output contracts with **mocked response fixtures**,
not a real inference, model accuracy estimate or acceleration result.

## Hard privacy and transport gates

- New separate `benchmarks/semantic_counterbalance/run_local_vllm.py`
  and `tests/test_semantic_counterbalance_local.py`. Do not modify the
  original SEM001 source, SEM002 scorer/receipt, or BENCH051 local runner.
- Reuse existing audited `benchmarks.context_challenges.run_local_chat_choice`
  helpers: `local_chat_endpoint`, `require_loopback_chat_endpoint`,
  `NoRedirect` and `parse_choice_reply`. Only exact loopback
  HTTP(S) `127.0.0.1`, `[::1]` or `localhost` origins; disable proxy
  environment inheritance; reject redirects and nonloopback routes
  **before** making any request. Do not retry.
- The direct low-level send helper **must** verify the entire input
  equals one of two expected SEM002 *public* prompt variants under its
  correct ID/order. The batch helper must reject anything except the
  exact full 36-case original public tuple *before* opening a connection.
  Private case paths/inline records are not accepted anywhere.
- Only original SEM002 model fields are transmitted:
  `id,text,focus,occurrence,candidate_a,candidate_b` (never
  `gold_choice,rationale,group,phenomenon`, corpus/source IDs, private
  reference files or case hashes). Server receives one fresh isolated
  request per variant. Reuse an identical fixed system instruction,
  temperature **0**, max_tokens **96** by default (bounded 1..512),
  per-request timeout **15 seconds** (bounded >0..300), and optional
  `enable_thinking=false` for supported local vLLM templates.
- There are exactly **72** requests (36 case IDs x 2 variants), no
  retries. Alternate original-first/swapped-first by original case
  ordinal so order effects cannot be trivially confounded with all
  original prompts always happening first. A nondeterministic model may
  still exhibit order/seed noise; do not claim identical predictions.
- Require one structurally valid reply with `finish_reason='stop'`,
  short JSON `{'choice_id': 'a'|'b'|null}`, exact original options;
  reject timeouts, truncated length, oversized response, bad choice,
  multiple choices, missing messages or malformed UTF-8. Stop on first
  failure and emit no partial benchmark score or receipt.
- Save **one single atomic, no-overwrite private-permission local JSON
  receipt** only after all 72 requests completed and original SEM002
  paired scoring validates. It includes the 72 public-ID choices, all
  paired scores, immutable public source/input SHAs, hash of local model
  identifier, frozen inference options and number of successful requests.
  Exclude raw Swedish prompts, original gold/rationale, the server URL,
  credentials, request/response body, private paths or API key. Never
  post the receipt to a public CI job automatically.
- Console success includes **aggregate** metrics only, no prompt or
  model name; error is a constant generic message with no exception
  strings, paths, response data or tracebacks.

## Frozen functional acceptance

- Offline fake local HTTP responses: one full **gold-copy oracle stub**
  returns correct `a/b/null` and swapped inverse for each original
  case (expected 36/36 joint, 72 calls); one **always-A server stub**
  shows 0/36 joint, 0/36 meaning-consistent, despite 15/36 separate
  source scores; one **abstain-all server stub** reports 6/36 joint,
  36/36 meaning-consistent and 0 answerable coverage.
  These are **mock controls, NOT actual model predictions**.
- A fabricated public case with different Swedish text, changed gold,
  extra field or forged order must fail even when passed directly to
  the HTTP send helper; verify **0 requests**.
- Reject remote URLs, userinfo, proxy/redirect injection, malformed
  transport response, length cutoff, oversized JSON, partial batch,
  bad decoding and invalid inference budgets, with no persisted output
  or sensitive logging.
- Atomic output race/existing file guard, correct source digest and
  unchanged original full SEM002 scorer/report fields. Test two
  `PYTHONHASHSEED` values and compare with original public SEM002
  offline tests and prior BENCH051 HTTP/privacy safety regressions.
- No real model scoring will occur in hosted CI. A user can run this
  later against their own local vLLM server. Preserve source/receipt
  experiment results and test failures. Do not call oracle stub accuracy
  language understanding or claim compound/synonym/metaphor gains.

## Scientific boundaries

This remains 36 public editorial, nonblind Swedish questions and no
independently verified publisher gold. Genuine model improvement requires
externally frozen model weights/revision, independent source-disjoint
Swedish annotations, proper selective-risk metrics and full inference
provenance. No model downloads, GPU CI, private data acquisition,
classification taxonomy or re-training are in scope.
