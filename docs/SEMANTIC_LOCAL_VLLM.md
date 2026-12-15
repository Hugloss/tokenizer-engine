# SEM003 — Run public Swedish meaning-choice pairs against local vLLM

SEM002 already measures whether an interpretation remains **semantically
the same** after swapping two candidate meanings. SEM003 adds a tightly
bounded local inference adapter, rather than asking users to build two
prediction JSONLs by hand.

This is an opt-in **public-case-only** feature. It has no bundled model,
GPU training, remote API support, corpus download, private knowledge-bank
intake or automatic update mechanism. To measure a model, you must already
have a local OpenAI-compatible vLLM `/v1/chat/completions` server running.

## One command to obtain both model predictions

```bash
PYTHONPATH=src:. python -m benchmarks.semantic_counterbalance.run_local_vllm \
    --model "my-local-served-model-name" \
    --base-url http://127.0.0.1:8000 \
    --output /tmp/sem003-paired-meaning.json \
    --disable-thinking
```

The example output path must not exist; the parent folder must exist.
The `--disable-thinking` option requests vLLM's
`chat_template_kwargs={"enable_thinking": false}` for models whose
chat template supports it. Omit it if your local model/template does
not accept this setting.

The runner sends **72 requests in total**: two different option orders
for each of the 36 original SEM001 public Swedish cases. It alternates
which order goes first by case number. Both presentations have identical
sentence text, focus occurrence, source bytes, instructions, temperature
0, reply budget and timeout; **only candidate A/B interpretations swap**.

The model receives a JSON prompt containing exactly `id`, `text`,
`focus`, `occurrence`, `candidate_a`, `candidate_b`; **no**
gold label, rationale, group, phenomenon or private source data.
The model must respond with one normal `finish_reason="stop"` and
JSON content:

```json
{"choice_id":"a"}
```

The value can be `"a"`, `"b"`, or `null` to abstain. A timeout,
malformed JSON, too many choices, `finish_reason="length"`, unusual
free-form reasoning output or an invalid option causes **a complete
run failure**, not a silently discarded row or a partial quality score.
Use `--timeout` (maximum 300 seconds, default 15) and `--max-tokens`
(maximum 512, default 96) to adjust the bounds if needed.

## Saved receipt and exact outcomes

On success only, one **atomic, 0600-permission, no-overwrite local JSON
file** contains the complete 36 original and 36 swapped model choices,
the source and two public prompt SHA256s, a SHA256 of the supplied local
model identifier, the exact inference settings, and the SEM002 paired
scorecard. Neither model name nor URL, API key, original Swedish prompt
text, private file paths or HTTP response bodies are stored in the
receipt. The terminal prints **aggregate** paired accuracy, answerable
coverage and order consistency only, not model names or per-case text.

The primary metric is **the number of cases interpreted correctly in
BOTH orders / 36**, with all six mandatory abstentions included. A
model that chooses A for all prompts gets 15/36 right per presentation
but **0/36 correct in both**. Abstain-all agrees in both orders yet
answers zero of 30 answerable cases; it gets only **6/36** jointly
correct. Report separate paired correctness, semantic consistency,
unselected answers and unsafe guesses. Never promote selected-only
accuracy without its answerable coverage.

An optional API key can be passed only to the loopback server via
`TOKENIZER_LOCAL_VLLM_API_KEY`; it is never placed in the receipt,
terminal output or source repository.

## Defensive transport and exact public-case admission

This implementation reuses the established BENCH051 local HTTP source
guards. Requests are restricted to exact HTTP(S) loopback origins with
the `/v1/chat/completions` path. Proxy inheritance is disabled,
redirects are rejected, and both the batch and **lowest-level send
function** independently require the exact unmodified public SEM002
prompt variant before HTTP. A private case, changed text, extra field,
non-loopback URL or incomplete source cohort is rejected without
transmitting its content. No retries or background work.

These checks reduce accidental disclosure; a local Python interpreter
or server under hostile control is **not** a cryptographic sandbox.
Never use this runner to send private question-bank text or proprietary
publisher content, even to a seemingly local endpoint.

## Verification versus actual model accuracy

[SEM003 frozen protocol](../benchmarks/semantic_counterbalance/PROTOCOL_SEM003.md)
requires three **offline, in-memory fake HTTP policies** to test the
runner's correctness: an artificial gold-copy server, always-A and
abstain-all. Their behavior proves only scoring/inference plumbing.
**No actual vLLM model or independent Swedish publisher gold has been
tested in this PR.**

Before interpreting any real local model run, record the exact model
weights/revision, prompt, source input digests, inference options and
hardware separately. The source is still publicly visible,
first-party editorial and nonblind, so the results are a diagnostic,
not held-out Swedish compound/metaphor/synonym generalization.

## Final exact-checkout qualification

[Original SEM003 mock-only run #49472683777](https://github.com/Hugloss/tokenizer-engine/actions/runs/49472683777)
successfully ran the public-case fake HTTP oracle and negative controls
under two seeded Python processes. [Final combined-main audit
#49473334304](https://github.com/Hugloss/tokenizer-engine/actions/runs/49473334304)
passed **522/522 standard-library tests**, **54/54 research-ledger
tests**, all source/privacy controls and **69/69 reviewed research
directories** after integrating the independent WSD013/WSD014 studies.
The intermediate source-inventory failure from an outdated checkout is
preserved in [RESULTS_SEM003](../benchmarks/semantic_counterbalance/RESULTS_SEM003.md).

The final merged artifact retains the **exact code tested** and removes
the temporary verification workflow. Local user-operated vLLM model
accuracy is still **not measured** here.
