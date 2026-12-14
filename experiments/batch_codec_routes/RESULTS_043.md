# EXP043 — One compiled codec-routing trace per distinct repeated word

**Result: predeclared opt-in repeated-work gate passed in both hash seeds
for both cheap byte and actual SentencePiece BPE callbacks.** No default
tokenizer, ranking algorithm, codec or consumer routing behavior was
changed. The new `CompiledStreamingRouteBatch` composes existing
EXP033 lexical evidence and EXP023 multi-depth route compilation.

## Original protocol, exact-source qualification and inputs

The [independent frozen protocol](PROTOCOL_043.md) was committed on
main `3af075605244a93d1dfdce8e7aab855af235bef9` **before the
new implementation or any timing**. The first complete measurement
occurred on exact GitHub source
`c561eb4989452b1d81e5c1808f7b3f830d9cb22a`:

[**Actions run #49383791352 — both jobs SUCCESS**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49383791352).

Both independent Linux jobs used **Python 3.11.18** and exactly two
CPU-affinity cores **[0,1]**, hash seeds **0** and **123**. The
additional dependency was frozen **sentencepiece==0.2.1**. The real BPE
model was trained **once before timing** from exactly the same synthetic
authored training text, and each arm timed actual C++ encode/decode
callbacks in addition to complete cold lexical preparation and
multi-depth route construction.

The 5 historical EXP033 author-controlled cohorts remained unchanged:
sparse (16 distinct ×4), dense (3×4), Unicode (12×4), unknown (16×4),
plus a **16 all-unique negative control**. For every original occurrence,
each timed arm produced the exact complete public
`CompoundTokenRoute` at k1/3/8/16. Both arms paid for
`prepare_streaming_batch()` and all requested routing work;
there was **no warm-only denominator or intentionally expensive codec**.
Seven alternating paired rounds × five cohorts × two codecs × two
hash seeds generated **280 original individual nanosecond timings**,
archived without deletion or outlier trimming:

- [Original seed-0 complete raw receipt](receipt_043_seed0.json)
- [Original seed-123 complete raw receipt](receipt_043_seed123.json)
- [Independent source, timing, codec and corruption auditor](audit.py)

The complete exact-route equality controls passed: **1,632 full
original public route comparisons per seed; 3,264 combined**.

## Cold end-to-end component speedups (baseline / reused)

Both arms use the **same already initialized lexical tokenizer** in a
given cohort and the same previously trained codec within that job.
Each timed arm includes preparing a fresh lexical batch and compiling
the full requested depth evidence; the reused arm compiles route
decisions **only once per distinct exact word**.

| Cohort | Byte seed 0 | Byte seed 123 | Actual BPE seed 0 | Actual BPE seed 123 |
| --- | ---: | ---: | ---: | ---: |
| Sparse repeated | **2.567×** | **2.581×** | **2.643×** | **2.721×** |
| Dense ambiguous repeated | **1.167×** | **1.201×** | **1.182×** | **1.181×** |
| Unicode repeated | **2.568×** | **2.547×** | **2.641×** | **2.630×** |
| Unknown repeated | **2.763×** | **2.715×** | **2.802×** | **2.795×** |
| **All-unique negative** | **0.992×** | **0.988×** | **1.002×** | **0.943× regression** |

All eight repeated cohort/codec conditions exceeded the prespecified
**>=1.05×** improvement threshold in **both** seeded jobs.
The observed reductions in actual encoder and decoder callbacks were
verified separately rather than inferred from a cache counter.

| Repeated cohort | Original physical encode→reused | Original physical decode→reused |
| --- | ---: | ---: |
| Sparse | 192→48 | 64→16 |
| Dense | 100→25 | 12→3 |
| Unicode | 144→36 | 48→12 |
| Unknown | 64→16 | 64→16 |
| **Unique control** | **48→48** | **16→16** |

The 75% callback reduction on repeated cohorts applies to this
fourfold duplicate workload, not a general corpus guarantee. The
all-unique control exhibits no callback reduction and can regress.
For dense ambiguous words, lexical ranking still dominates enough
that a 75% reduction in codec calls yields only ~1.18× total gain.

## Reproducible identities and a real-model limitation

Both jobs used an identical independently authored training text
SHA256: `e285ff3d29b288bcf0b3b52e067cc9112db38a2fadcda4c566e3f615f860362d`.
The actual BPE trainer used `vocab_size=512`, byte fallback,
identity normalization, no BOS/EOS/pad, no dummy prefix, deterministic
training-text order and two configured training threads.
It realized **512** tokens in both runs.

**The two trained model file hashes were different:**

| Seed | Original BPE model-file SHA256 |
| --- | --- |
| 0 | `0f618c2c7db3cfae42ab4d8cb3876249eb6e60fe60792c5aa5fa388e2044232d` |
| 123 | `77626fcd9ef63c7a86e20e738e0f174e066f1cd75f0e585fa6fd0155a499dfee` |

The exact complete route-output digests **matched across the two
independent seeded jobs**, but this does not prove trained-model
byte reproducibility. The model binaries themselves are not archived,
so the auditor can verify their **recorded identities**, trainer inputs,
source commits, complete timing arrays and output hashes but cannot
recompute a model file SHA from bytes unavailable in this repository.
Both original job artifacts and distinct model identifiers remain
visible through the GitHub run.

## Engineering decision and limitations

**Accept this feature as an explicit opt-in composition layer only.**
The original codec router still protects known whole-word collisions,
validates UTF-8 bytes and budgets, and retains exact public result/callback
semantics. The new batch compiler requires an already prepared trusted
same-instance lexical batch and an unchanged deterministic codec.
It has no shared cross-codec cache, latent source reloads or model
training side effects. Duplicate queries return the **same immutable
compiled route** with zero additional lexical or codec callbacks.
The all-unique first-use control and EXP023's high-depth fail-closed
caveat remain material limitations.

This is a fictional lexical component and **real SentencePiece BPE codec
routing** experiment, not evidence that a learned vocabulary improves
natural Swedish segmentation, resolves `bilade` word senses, achieves
lower causal language-model bits-per-byte, improves end-to-end vLLM
throughput, saves peak RSS, or generalizes to a production corpus
with a different repetition distribution.
