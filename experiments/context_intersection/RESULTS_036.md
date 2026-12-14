# EXP036 — C-level exact Jaccard on compiled context evidence

**Outcome:** Qualified component improvement for the *explicitly opt-in*
compiled context comparison method. Keep the original WSD006
`compare_prepared_contexts()` as the **default**: constructing cached sets for
one-off pairs is still a measurable regression.

## Preregistration and identifier correction

[EXP036 protocol and amendment](PROTOCOL_036.md) preserved the original,
unchanged experiment hypothesis, fixed 64-context/256-pair synthetic
fixture, three arms, both deterministic hash-seed jobs, nine rotated paired
triplets per scenario and frozen >1.05× success gates. This study was first
committed as EXP035, before the independent streaming-batch study in PR #52
also adopted that number. The old protocol commit remains in history, and
its complete first checkout receipts are retained
[**separately**](PRE_RENAME_036.json); they are **not counted toward the
EXP036 preregistered acceptance gates**. Renaming did not change the
algorithm, inputs, tests or gates.

## Source and controls

Three source-identical workload arms:

- **A: Original WSD006 direct:** `compare_prepared_contexts()`, repeatedly
  rebuilding eight Jaccard input sets per pair.
- **B: Existing EXP032 compiled:** reusable immutable source sets and Python
  membership counting; no temporary new set during pair comparisons.
- **C: EXP036 native:** the exact same public compiled sets plus
  `len(left & right)` in native code; one small temporary intersection
  object per Jaccard feature, no source tuple-to-set reconstruction.

**Original/official timing checkout:**
`0d9de8dd370b7413945fb3c6029753f38a2c735b`.
[Successful two-seed run #49371723927](https://github.com/Hugloss/tokenizer-engine/actions/runs/49371723927).
Both independently executed Python **3.11.18** with exactly two pinned
CPUs **[0,1]**, hash seeds **0/123**, nine rotated 3-arm rounds per 3
precommitted scenarios per seed, **162 original individual timings**,
3 untimed warm-ups. Both executions passed all **512** exact
forward/reverse nine-field pair checks and original source/fixture SHA256
pins. Original complete timing arrays are in
[`RECEIPTS_036.json`](RECEIPTS_036.json), independently audited and not
combined into unsupported across-run medians.

## EXP036 official preregistered results (median milliseconds)

| Seed | Scenario | A: original | B: EXP032 | C: native | B/C | A/C |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | Warm, four consumers | 5.552454 | 5.017440 | **3.417111** | **1.4683×** | 1.6249× |
| 123 | Warm, four consumers | 5.665645 | 5.167439 | **3.560436** | **1.4514×** | 1.5913× |
| 0 | Build-inclusive, four consumers | 5.601939 | 5.156020 | **3.548630** | 1.4530× | **1.5786×** |
| 123 | Build-inclusive, four consumers | 5.722001 | 5.385318 | **3.703445** | 1.4541× | **1.5450×** |
| 0 | One-off 256 pairs | **1.475564** | 2.136325 | 1.732185 | 1.2333× | **0.8519× regression** |
| 123 | One-off 256 pairs | **1.479172** | 2.262685 | 1.812318 | 1.2485× | **0.8162× regression** |

Both precommitted criteria passed in both official runs:
- **B/C warm >1.05×:** observed **1.4683× / 1.4514×**.
- **A/C including construction >1.05×:** observed
  **1.5786× / 1.5450×**.

**Negative evidence preserved:** C is still **17.4%–22.5% slower** than
direct A when each pair must compile its own source sets. This does not
justify automatic construction, dynamic caching or a default change.

## Additional pre-rename observational evidence, kept separate

[Run #49371374222](https://github.com/Hugloss/tokenizer-engine/actions/runs/49371374222)
completed both seed jobs on the original, otherwise equivalent source
commit `13e77025f456a9d53ff249651f82b704b8aa3103`, before renaming:
warm B/C **1.4359× / 1.4266×**, build-inclusive A/C
**1.5306× / 1.5047×**, one-off A/C
**0.8374× / 0.8124×**. These **162 additional** original raw values are
all archived in [`PRE_RENAME_036.json`](PRE_RENAME_036.json) and
audited with their **different original source-byte hash pins**.
They support consistency but cannot replace the official acceptance trial.

## Public API scope and warning

EXP036 improves the existing **opt-in**
`tokenizer_engine.context_sets.compare_compiled_contexts()` by replacing
one internal membership-scanning operation. The immutable public
`CompiledContextSets`, `compile_context_sets()`, prepared source,
document fingerprints, codepoint/UTF-8 offsets and all nine feature
calculations remain exactly unchanged. Four derived sets are still
individually inspectable; the C-level comparison may allocate short-lived
intersections and therefore uses a different memory/CPU tradeoff.
The direct `compare_prepared_contexts()` remains unchanged, and compiled
sets are never automatically created on a first request.

Only synthetic **contextual feature** throughput was measured. No
real-Swedish word-sense accuracy or compound-segmentation accuracy, causal
language-model loss, SentencePiece encoding throughput, end-to-end
model latency, peak memory or vLLM performance is established. Gains on
a different document size, pair topology or allocator need separate
measurements. The earlier WSD006 real-Swedish negative statistical
result remains unchanged.
