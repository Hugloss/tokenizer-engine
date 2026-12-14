# BENCH051 — Public-only local chat-model accuracy probe

The BENCH050 meaning-choice task has **65 authored public Swedish challenge
examples**: compounds, figurative vs literal senses, idioms, synonyms,
negation, pragmatic irony and reference ambiguity. BENCH051 introduces an
optional **standard-library-only client** for a locally hosted vLLM or other
OpenAI-compatible chat-completions server. It makes no claim that a tokenizer
alone can infer context or that an actual model has been evaluated yet.

## Run with a trusted local server

Start a chat-template-capable model behind a **loopback-only** API (vLLM chat
completions endpoint `/v1/chat/completions`). For Kubernetes, use local
`kubectl port-forward` to bind a loopback port. Do not expose the vLLM port
or unauthenticated inference endpoints to the public internet; vLLM warns
that API-key authentication does not protect all server endpoints.

```sh
python -m pip install -e .
# A separate local terminal runs your trusted vLLM server on 127.0.0.1:8000.
python -m benchmarks.context_challenges.run_local_chat_choice \
  --model YOUR_SERVING_MODEL_ID \
  --base-url http://127.0.0.1:8000 \
  --max-tokens 96 --timeout 15 \
  --output /tmp/meaning-choice-vllm-run-01.jsonl

# For models whose chat template supports this opt-in option:
python -m benchmarks.context_challenges.run_local_chat_choice \
  --model YOUR_SERVING_MODEL_ID --disable-thinking \
  --output /tmp/meaning-choice-vllm-no-thinking-01.jsonl

python -m unittest discover -s tests -p test_local_chat_choice.py -v
```

If the local server requires a key, pass it in the local environment using
`TOKENIZER_LOCAL_VLLM_API_KEY`. The client does not print that key, HTTP
request bodies or raw model output. Use a unique new output path per model
and per run so negative results remain available. No GitHub Actions job is
created or required; run heavy GPU work locally or on your own cluster.

## Exact input and response contract

The script is **hardwired to the checked-in public BENCH050 cases**. Even a
direct programmatic call rejects cohorts that differ from that exact public
fixture **before opening any HTTP connection**. The lowest-level HTTP request
helper also checks the exact public text and options, preventing direct-helper
bypass. It calls
`model_inputs()` to remove `gold_choice`, `rationale`, `group` and
`phenomenon` before making any request. There is NO `--private`,
`--cases`, arbitrary dataset-input path, remote URL or upload command. A
non-loopback origin, redirect or proxy use is rejected rather than sending
any material elsewhere. Running a local model process is a separate trust
decision: the client is not a network sandbox.

Each request uses chat-completions with `temperature=0`, one public case at a
time, and an explicit short `max_tokens` budget. The model must reply with
**exactly one JSON object**, e.g. `{"choice_id":"b"}` or
`{"choice_id":null}` for insufficient context. A response with unrecognized
choice, explanation text, malformed JSON, abnormal finish reason, excessive
response body, transport failure, or timeout makes the **whole run fail**.
No partial receipt or misleading score is written. In particular, failures
are **not counted as correct abstentions**.

Only after all 65 requests succeed does the script atomically write one
`{"id":"mc-0001","choice_id":"..."}` line per example to a *new*
local output file and print aggregate BENCH050 metrics. It never writes
prompts, model response bodies, or full answer text to the receipt. The
full-denominator contract, abstention-control accuracy, clear-case coverage,
selective accuracy, per-phenomenon accuracy, and whole-contrast-group metric
remain unchanged. Keep temperature, context length, token budget, system
prompt, model ID, and server settings fixed for a comparison; this is a
small public **challenge set**, not a held-out real Swedish generalization
claim. Retain all unsuccessful and interrupted attempts separately.

## Limitations and future gated evaluation

- Different model chat templates may not support `enable_thinking=false`.
  The optional flag must not be used by default for models without that
  setting. Reasoning text or truncation fails the strict response contract.
- Since the public gold is released, exposure during training or prompt
  tuning can inflate scores. A private, independent, human-reviewed test
  cohort requires separately established rights and **must not** be sent
  through this public-only client.
- No real model weights or GPU server are bundled. Fake HTTP integration
  tests establish protocol and privacy boundaries, **not model accuracy**.
- This check selects an interpretation from given options. It does not
  certify free-form synonym generation, grammatical rewriting, or compound
  decomposition accuracy. Those need independent evaluations.

Reference: vLLM's maintained OpenAI-compatible server documentation:
https://docs.vllm.ai/en/stable/serving/openai_compatible_server/
