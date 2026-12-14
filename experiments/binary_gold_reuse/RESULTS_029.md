# EXP029 — Explicit reuse of immutable gold and case-ID evidence across models

**Completed 2026-12-14.** This is a **task-neutral, synthetic binary evaluation component** benchmark and API; **not** a new Swedish Word-in-Context model, language-model tokenizer, classifier accuracy gain, pretrained model, or vLLM throughput measurement.

## Source and public API

- [Protocol](PROTOCOL_029.md) preregistered **before implementation and timing** at commit `5e680d6937db4655f55980463bfb71cdb9424a47`, on merged WSD007 source at main commit `8049c45c86a4973daba6093472acc14eb50ddd88`.
- Frozen implementation, public tests and benchmark source at `816e6300340ca434b141a98c0300f2d0e179d506`, before any timed receipt was produced. [Pinned source hashes](receipt_029.json) are independently checked in [audit.py](audit.py). The historical source files `paired_binary_eval.py`, WSD007 protocol, receipts, comparison methods and trained WSD006 baselines are **unchanged**.
- New opt-in `tokenizer_engine.binary_gold_reuse.CompiledBinaryGoldCohort` exposes the original **source-order IDs**, **gold tuple**, **precomputed sorted IDs**, an explicit **read-only `index_by_case_id`**, versioned source `scope` and strict SHA-256 gold identity. These are **public, immutable, caller-owned derived structures**—not a hidden global cache.
- `compile_binary_gold_cohort(source: BinaryEvaluationSnapshot)` scans a *previously prepared* source object once, validates source map/labels and recomputes its gold SHA **once** for corruption safety. `prepare_predictions_for_cohort(compiled,predictions)` consumes one model stream exactly once and returns the original public `BinaryEvaluationSnapshot` type, preserving exact source-order cases, full gold hash, decision SHA, abstentions, public by-ID evidence and rational downstream paired comparisons. It rejects missing/extra outputs, numeric/character proxies, duplicate source identities and budget overflow.
- This is not a data-source rights certificate: caller-supplied original source provenance still matters. No publisher source files are reopened; no original gold is revalidated/rehashed per model. The default `prepare_binary_evaluation` remains unchanged and is recommended for one model or any source modification.

## Controlled original synthetic comparison

Original benchmark grid: **999 fictional records, exact source IDs containing å/emoji**, 1, 4, 8 and 16 deterministic fictional model prediction streams (including explicit abstentions). No real Swedish corpus or model fitting. Exactly **two CPU affinity cores [0,1]**, Python **3.13.18**, hash seed **0**, **nine alternating timing pairs** per width, with full reference snapshot/decision SHA and exact rational comparison equivalence checked before timing.

**Each cold timing pays for all source preparation + SHA validation and the compiled cohort.** Warm explicitly excludes already prepared source/compiled-index construction.

| Fixed model count × 999 cases | Repeat original source per model | Compile source once, **cold** | Cold speedup | Prepared source, **warm** | Warm speedup |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 model | 1.084906 ms | 2.081629 ms | **0.521× regression** | 0.585718 ms | 1.852× |
| 4 models | 4.299074 ms | 3.868922 ms | **1.111×** | 2.337417 ms | 1.839× |
| 8 models | 8.767125 ms | 6.319960 ms | **1.387×** | 4.705301 ms | 1.863× |
| 16 models | 17.166571 ms | 11.077711 ms | **1.550×** | 9.357340 ms | 1.835× |

The first standalone original source preparation took **1.632958 ms**, and the first standalone source index compilation **0.897171 ms**, both **single observations, not medians**. All **36** original alternating pairs and their **108 individual wall-time samples** (reference/cold/warm) are retained, including the severe one-model regression. Original raw receipt [`receipt_029.json`](receipt_029.json) has **11,311 bytes**, SHA-256 `1e75920e979b53896c5f3e408cff6b5375e1439c862d6ac0cee8ec6830ec55fb`.

**Measured decision:** cold reuse meets the original `≥1.05×` component adoption gate **only at 4/8/16 models**, not one. Keep default one-model path unchanged. Even at four models, the benefit on this CPU is modest; other workloads may reverse the result. No production/server throughput or peak Python heap allocation was measured.

## All completed original runs and negative evidence preserved

The original temporary benchmark workflow generated **three additional, unplanned but completed** exact same-source runs while evidence and tests were committed. Each original raw JSON, all 36 paired rounds and cold regressions is preserved as a **separate receipt**, never silently pooled into the primary medians:

| Original GitHub run | Original receipt SHA-256 | Cold 1-model | Cold 4-model | Cold 8-model | Cold 16-model |
| --- | --- | ---: | ---: | ---: | ---: |
| [#49325729684](https://github.com/Hugloss/tokenizer-engine/actions/runs/49325729684) **primary** | `1e75920e979b53896c5f3e408cff6b5375e1439c862d6ac0cee8ec6830ec55fb` | 0.521× | 1.111× | 1.387× | 1.550× |
| [#49325812193](https://github.com/Hugloss/tokenizer-engine/actions/runs/49325812193) repeat | `be2e219dcea5a33aedb506f9abcfbefca70a554a7af595446ffaaa01ea215a44` | 0.496× | 1.089× | 1.347× | 1.537× |
| [#49326324475](https://github.com/Hugloss/tokenizer-engine/actions/runs/49326324475) repeat | `836f4514df06999afd42b1ebeb642236882ed07d20bbe8140eaf3f63a21c88bd` | 0.450× | 1.091× | 1.351× | 1.543× |
| [#49326379830](https://github.com/Hugloss/tokenizer-engine/actions/runs/49326379830) repeat | `5e45dccc17f98a7e8acfdbdeb2be868e88ae40f53236b40bf28840309716c9c8` | 0.506× | 1.086× | 1.337× | 1.519× |

All **144 original paired rounds and 432 wall-time timing samples** are archived across the four runs. Each run also contains two separate single-source-build observations, not part of the paired medians. The exact [RECEIPTS_029.json](RECEIPTS_029.json) manifest binds every run and raw SHA-256; [test_replays.py](test_replays.py) checks each complete source/prediction and all negative cases without hiding any run.

## Independent qualification and limits

- [Source-bound independent original receipt auditor](audit.py) regenerates all original 999 pseudo-case IDs/gold and predictions **without importing the timing generator**, validates every WSD007 snapshot (source-order, public map, gold and decision SHA-256) and every paired comparison's exact rational result. It checks all four widths, source files, 36 timed rounds/ordering, exact medians/regression flags, nonmedian tampering, malformed receipt and unsupported model claims.
- The [public API tests](../../tests/test_binary_gold_reuse.py) include **300 independent randomized/source parity cases** plus 81 complete four-position True/False/None combinations, zero/maximum budgets, source-key drift and one-read generators. The [auditor tamper controls](test_audit.py) and [all-run preservation checks](test_replays.py) reject forged speedups, source hash substitutions, missing original arms and artificially removed cold regressions.
- A clean GitHub checkout on standard two CPU cores first passed **8/8 public API tests under each hash seed 0,123**, WSD007 compatibility 10/10 and completed the four-arm original benchmark. A separate [independent audit run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49326538579) passed **7/7 original auditor controls** and **8/8 public API tests under each seed**, and independently regenerated **29/29** public-model snapshots (1+4+8+16).
- Original source test and timing scripts were not modified after the original source freeze. Temporary CI workflows are removed after qualification. Any complete extra timings are preserved in exact original JSON rather than re-estimated or aggregated.
- **No** Swedish sense prediction accuracy, original publisher corpus, per-mention lexical IDs, source-disjoint semantics, trained generative tokenizer, autoregressive bits-per-byte, vLLM throughput or production memory improvement was measured. Do not rank this generic binary evaluation component against compound-tokenizer or full-model benchmarks.

**Conclusion:** reuse and expose expensive original gold/ID information once when **multiple binary predictors share the same validated cohort**. Keep the existing one-shot WSD007 path by default, because its extra compilation costs nearly double latency for one model on this synthetic fixture.
