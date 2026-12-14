# WSD003-L — Indexed lexical-form lookup reuse: benchmark result

**Completed 2026-12-14.** Positive component-level lookup speedup on fictional data only; **no** Swedish WSD, synonym-precision, compound-segmentation or end-to-end tokenizer improvement claimed.

## Provenance and frozen design
- [Pre-timing protocol](LOOKUP_PROTOCOL_WSD003.md) committed at `78c984c47f773e3aa2e50b2de806e9dc317db4f0`.
- Frozen source [benchmark_lookup.py](benchmark_lookup.py) committed at `45e0b8a94416c2ee8079d70b07f4965420ac4589`, Git blob `4c6593b986286e1700bb88314a47c496f060eb64`, full SHA-256 `14590a7302067555e532109f9a251423ecac1d0d59314452b52dfa4d4bc202cb`.
- All `1,500` record names are fictional; `10,000` deterministic queries with seed **12033**, exactly 7,500 hits and 2,500 misses. Fixture SHA-256 `d60c56682dc90f9ad0b5cc6c07d058a4747d7275f5f99ea7d83f72ba796218d0`. Immutable lexicon source fingerprint `6e5aab4619ad75b4d9d9e0662c75a19448402396bfc53a0e00bdfc54779a644b`.
- All 10,000 indexed queries were checked against an independent **full source-form scan** before timing; the scan was provided a prebuilt `sense_id` dictionary at no cost (favors scan reference).
- Python **3.13.5**, exactly **two CPU cores, affinity [0,1]**, five paired repetitions (alternating arm order), same query sequence, no disk/network or model inference in the timed loop.

## Results

| Isolated repeated lookup metric | Repeated scan | Reused indexed lookup |
| --- | ---: | ---: |
| Median time, 10,000 queries | 0.259697 s | **0.010976 s** |
| Correct matches over cohort | 7,500 | **7,500** |
| All individual timing samples | 5 | 5 |
| Steady-state median ratio | reference | **23.6598× faster** |

The index itself costs **0.076903 s to build**, including source validation, immutable indices, manifest serializing and SHA-256.

- **First 10,000 queries including initial build:** `0.076903 + 0.010976 = 0.087879 s`; compared with `0.259697 s` scanning, **2.955× end-to-end faster** for this one synthetic workload.
- **Estimated break-even:** **3,091.9 queries** from the observed build cost and median marginal difference, *not a separately measured 3,092-query sample*.
- **Negative tradeoff:** fewer than about 3,092 lookups could be slower when index construction is included. This is a cost of eagerly building all 1,500 entries.
- This is not a scaling law for 670k+ published lexemes, not a memory benchmark, and not an end-to-end language-model speedup. Additional lexicon sizes, cache miss patterns, input sources and memory budgets remain untested.

## Evidence and independent verification

[Original 1,121-byte JSON receipt](receipt_lookup_WSD003.json), SHA-256 `b6d79d3c0a92d4d5c7e00eb8666f06bc250d09517489e39caa54f99340425baa`, retains all **10** individual raw timing samples, initial build cost, source identity, fixture hash, match counts and calculated speedups.

[Independent auditor](audit_lookup.py) rechecks full receipt bytes, source SHA, regenerated fictional fixture, 10,000 query result parity, all matched counts and timing arithmetic without asserting that non-deterministic wall times can be recreated. The six [auditor tests](test_audit_lookup.py) cover original replay integrity, corruption rejection, deterministic inputs, no index rebuild and refusing to overwrite an existing receipt.

Run:

```bash
PYTHONPATH=src:. taskset -c 0,1 \
    python experiments/sense_lexicon/benchmark_lookup.py \
    --output /tmp/wsd003-new-lookup-receipt.json

PYTHONPATH=src:.:experiments/sense_lexicon taskset -c 0,1 \
    python -m unittest discover \
    -s experiments/sense_lexicon -p 'test_*.py' -v

PYTHONPATH=src:.:experiments/sense_lexicon taskset -c 0,1 \
    python experiments/sense_lexicon/audit_lookup.py \
    experiments/sense_lexicon/receipt_lookup_WSD003.json
```

**Conclusion:** Once a dictionary/sense graph is built, exposing and reusing a precomputed surface index prevents repeated O(number-of-forms) scans per lookup. The measured gain is real for this isolated fictional workload but has a substantial initial build cost. Keep both timings and the unfavorable small-workload tradeoff when deciding whether to reuse the index in a consumer.
