# SEM003 — Safe local public-only paired semantic model runner

**Qualification: PASS for in-memory mock transport and correct
source-bound paired scoring; actual language-model accuracy NOT TESTED.**

This extends merged SEM002's unchanged 36 original first-party public
Swedish compound/metaphor/synonym meaning choices with a single local
OpenAI-compatible `/v1/chat/completions` runner. The same chosen model
receives exactly two choice-order presentations per public original
question: **72 requests in total**. The first-arm order alternates by
case ID ordinal, while input text/focus and request options are identical.
Only candidate A/B interpretations reverse.

## Original protocol and exact source

[SEM003 preimplementation protocol](PROTOCOL_SEM003.md) committed at
`6829146e1c32761d564943f72427a02606ae25e2` before source code,
tests, or any fake model responses. Starting main
`d6ff13873e15582903e0d36a3a0552549609283b`.

Original measured fake-HTTP source commit
`b035182ec2084989c200e21337afd1e58b506679`.
[Successful GitHub CI #49472683777](https://github.com/Hugloss/tokenizer-engine/actions/runs/49472683777),
Python 3.11.18 on Ubuntu, hash seed 0/123. There was **no real model
server** in this run. Source Git blobs:

| Exact unchanged/added input | Git blob |
|---|---|
| New runner `run_local_vllm.py` | `f05006e5542d9d5a4701fe6ce29fed829ac573f1` |
| New fake-HTTP tests | `8557f1a9a025488560bbd4d23d7ea2072f76b3ac` |
| Original SEM002 scorer | `6c301553eb7228eb05c78cc041474619e996a49a` |
| Original BENCH051 HTTP guards | `95e00d4aab0627fbaa20e4ae711913fc1c103cf0` |
| Original SEM001 public cases | `d82748b4943ced5b2e1e89539e09d836afc27c3d` |

No original source case or label was changed. SEM001 public case SHA256:
`51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689`.

## Mandatory fake-HTTP correctness and negative controls

The fake server receives a real `urllib.request.Request` payload in
memory and returns an authored, controlled ChatCompletion JSON response.
**It is a stub that reads gold from the unit test**, not a trained model.

| Offline fake policy | Requests completed | Paired jointly correct / 36 | Same semantic meaning / 36 | Clear coverage |
|---|---:|---:|---:|---:|
| Test-only copied-gold oracle | 72 | 36 | 36 | 30/30 |
| Always A, ignores meaning | 72 | **0** | **0** | 30/30 |
| Abstain all | 72 | **6** | 36 | **0/30** |

The test verifies exact interleaving: original then swapped for the
first case, swapped then original for the second, and so forth.
Each model prompt contains ONLY the original SEM002 `id,text,focus,
occurrence,candidate_a,candidate_b` fields, never public gold,
rationale, phenomenon/group or private source data.

Both the direct HTTP helper and the complete 36-case batch reject
altered text, forged case IDs, private extra fields, incorrect option
order, missing or reordered examples and nonloopback endpoints before
any HTTP call. Reuse of BENCH051's bounded reply parser rejects
`finish_reason=length`, oversized/invalid UTF-8/multiple-choice/invalid
option responses; failures abort without partial scores. No proxies,
redirects or retries. Existing receipt is never overwritten; atomic
local receipt has restrictive **0600** permissions, and direct saving
independently recomputes the original public paired score to refuse
forged or incomplete data. Model identifier is stored only as SHA256;
endpoint, model name, API key and original prompts are omitted.

## Original exact checkout qualification

[Original successful run #49472683777](https://github.com/Hugloss/tokenizer-engine/actions/runs/49472683777)
completed **14/14 new fake-HTTP safety/API tests at each hash seed 0
and 123**, prior SEM002 scorer **18/18**, historical source-pinned
SEM002 receipt/tamper auditor **14/14**, existing BENCH051 local model
source/privacy controls **9/9**, SEM001 semantic controls **11/11**,
research ledger **54/54** over **67 reviewed research directories**,
and the entire selected standard-library package suite **509/509**
with **zero failures, errors or skips**. Three named optional PyTorch
modules were **not run**, not represented as fully qualified neural
compatibility.

## Scientific status, usage and boundaries

**The actual model's predictions, meaning-choice accuracy, paired error
rate, real Swedish generalization and latency are all UNMEASURED.**
There are no pretrained weights, GPU CI, remote network calls, private
learning bank, new sources, benchmark gold changes or trained
tokenizer improvements in this experiment.

To obtain a **real** diagnostic, independently run your preferred
user-operated local vLLM server with a frozen model revision and
execute the explicit [local-only command](../../docs/SEMANTIC_LOCAL_VLLM.md).
It saves a single source-bound complete result. Then assess paired
joint correctness, order consistency, abstention and error/coverage
under the *public, nonblind* 36-case limitation. Do not call a mock
36/36 oracle actual language understanding or a heldout Swedish metric.

## Final latest-main qualification and recorded research-inventory blocker

SEM003 was reconciled with merged independent WSD013 cue-safety and
WSD014 train-only Swedish WiC accuracy studies on upstream main
`081fe96937cbcc76516bef92625c420b769e112b`.
The original SEM002 public source, scorer and its two complete seeded
receipts retain their exact prior Git source blobs.

The first combined [workflow #49473005264](https://github.com/Hugloss/tokenizer-engine/actions/runs/49473005264)
**FAILED** at the read-only research inventory: the independently merged
WSD014 directory was not yet present in the editable review registry
on that older checkout. SEM003's mocked HTTP and prior SEM002
score/source controls **passed** before the inventory gate stopped the
job. That unsuccessful combined verification is retained rather than
claimed as a complete pass or confused with a model error.

Upstream main subsequently gained the reviewed WSD014 evidence.
The SEM003 branch was reconciled by overlaying **only its own seven
new source/docs/workflow paths** over current main, retaining all
WSD013 and WSD014 implementation, data-receipt and review files.

The [final combined exact-checkout run #49473334304](https://github.com/Hugloss/tokenizer-engine/actions/runs/49473334304)
**SUCCEEDED** at commit
`648bea33cab8b78c51ba5813d7adee8435473d35`:
SEM003 fake-HTTP tests **14/14** under *each* hash seed 0/123,
old SEM002 evaluator **18/18**, original SEM002 receipt and tamper
auditor **14/14**, BENCH051 public-only local HTTP privacy **9/9**,
SEM001 **11/11**, research-ledger tests **54/54**,
**69/69 reviewed study directories**, and the standard-library
package suite **522/522**, **zero failures, errors or skips**.
Three named optional PyTorch-dependent modules were **not run** on
the lightweight Python 3.11 checkout and are not represented as a
passing neural suite.

No additional fake-model parameters were tuned after the original
source check. The original source candidate and the unchanged SEM002
scoring semantics are version-pinned; **no real model query, GPU or
publisher-data evaluation was performed**. The temporary branch-only
GitHub Actions workflow was **removed after** combined verification
so no permanent hosted CI is added.
