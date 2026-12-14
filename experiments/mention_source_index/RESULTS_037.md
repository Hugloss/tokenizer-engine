# EXP037 — One original source word traversal for many annotated mentions

**Decision:** qualified large, workload-specific improvement for
**explicit multi-mention source reuse**. Existing one-off
`prepare_mention_context()` stays the default because initial index
construction regresses badly on the frozen single-mention control.

## Frozen protocol and original exact-checkout evidence

[Prespecified protocol](PROTOCOL_037.md) → [two-seed exact-checkout
run #49373267260](https://github.com/Hugloss/tokenizer-engine/actions/runs/49373267260)
→ [all original timing observations](RECEIPTS_037.json)
→ [independent receipt and mutation auditor](audit.py).

The exact measured repository head is
`9b8f401e59cc2af41cb05202b24b7f76ea28715e`.
Each job uses Python **3.11.18**, hash seed **0** or **123**, and exactly
two pinned CPU cores **[0,1]**. Nine alternating paired timing rounds
per scenario, three warmups, raw monotonic nanosecond values and no
removed outliers. **108** original raw observations:
2 seeds × 3 scenarios × 2 arms × 9 rounds. These remain unpooled.

The authored text contains **768 fictional clauses**, 2,112 extracted
original word spans and 768 occurrences of `bilade`; **128**
deterministically selected original mention spans are prepared for each
batch. Compound/word meaning is *not* labeled. The index is compiled from
the already parsed `ContextDocument`, not by rerunning token extraction.

The exact `PreparedMentionContext` output (all public fields, full token
tuples, local bigrams and character trigrams, source SHA256, exact
Unicode/UTF-8 offsets and neighbors) matched the original for
**128/128** source mentions in **each** independently seeded job, and
the complete output digest matched across jobs. A separate unit test
instrumented the original `document.words` iterable and proved the
index builder traverses it once and all subsequent preparations do
not traverse it again.

## Recorded component latency (millisecond medians)

| Exact cohort | Seed | Existing direct | Indexed source | Direct / indexed |
| --- | --- | ---: | ---: | ---: |
| Warm 128 mentions, prebuilt source index | 0 | 23.647416 | 2.233392 | **10.5881×** |
| Warm 128 mentions, prebuilt source index | 123 | 23.362093 | 3.078306 | **7.5893×** |
| Cold 128 mentions, index build included | 0 | 23.578092 | 2.701552 | **8.7276×** |
| Cold 128 mentions, index build included | 123 | 23.604863 | 3.773887 | **6.2548×** |
| Cold **one** mention, index build included | 0 | **0.180480** | 0.506718 | **0.3562× regression** |
| Cold **one** mention, index build included | 123 | **0.344334** | 1.157402 | **0.2975× regression** |

The preregistered primary cold-batch criterion (direct/indexed
**>1.05× in both independent jobs**) passed by a substantial margin.
One-off index construction was **2.81–3.36× slower** than using the
original direct method, so the index must **not** be allocated
automatically or for a one-off mention.

## Mechanism and remaining cost

The old original method loops across **all** `ContextDocument.words`
twice *per mention*, doing redundant casefold and span tests.
A 128-mention batch therefore incurs **256 full source word walks**.

The new opt-in `CompiledMentionSource` performs **one source word
walk** during compilation, deriving three public immutable tuples:
word-start codepoint coordinates, word-end coordinates, and casefolded
word surfaces. For each mention, two `bisect` searches find word spans
fully before/after the annotation and skip every overlapping span.

The original `full_tokens` tuple must still be materialized for
each mention to preserve the established public contract, so copying
is **still linear in the document length per mention**. This experiment
does **not** show asymptotic O(words+mentions) execution or bounded
memory for very long documents, nor does it test highly heterogeneous
multi-document traffic, GC pressure or peak heap growth.

## Limits and consumer guidance

[Public API guide](../../docs/COMPILED_MENTION_SOURCE.md).
The original one-shot method, `ContextDocument.from_text`, and
WSD006/EXP032/EXP036 features and scores remain unchanged.
The source is already parsed **once** for both competing arms before
timing, so these numbers **exclude initial ContextDocument construction**
equally and **include the new index construction only in cold arms**.
Do not interpret the component ratio as full end-to-end parsing/inference
speedup.

No publisher dataset is included; all clauses are fictional.
This is **not evidence of better real Swedish sense selection, correct
morphology, a newly trained tokenizer, lower language-model
cross-entropy, better token compression or vLLM throughput**.
The historically weak WSD006 real-Swedish statistical result remains
unchanged. Source rights and external data checks are independent.
