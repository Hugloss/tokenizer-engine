# CHAREVID003 native results

Run 50088691456, job 154428711244, tested head 41941e55ea7c61bad6d453ab8d0a71f35ed141ff. Raw receipt experiments/indexed_char_evidence/native_hoisted_run_50088691456.json, blob 0308d51b783b5059a5b2c86d378590895edb86fe.

16 workloads, 512 timings, 512000 reference scores and 1536000 candidate comparisons. Correctness gate passed. All 64 medians recalculated from raw timings with zero mismatches.

Sum of workload medians (ns): ordinary 820922011.5; indexed 307388714.5; hoisted 249587859.5; grouped 95174187. Hoisted wins 16/16 against indexed; grouped wins 11/16 against hoisted.

Negative grouping results (percent slower than hoisted):

```json
[
  {
    "seed": 185,
    "alphabet": "ab",
    "unique": 1000,
    "groups": 992,
    "slowdown": 7.032723871155855
  },
  {
    "seed": 185,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "unique": 1000,
    "groups": 1000,
    "slowdown": 47.35605739730331
  },
  {
    "seed": 186,
    "alphabet": "ab",
    "unique": 1000,
    "groups": 981,
    "slowdown": 8.39122072110554
  },
  {
    "seed": 186,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "unique": 1,
    "groups": 1,
    "slowdown": 0.340538204819385
  },
  {
    "seed": 186,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "unique": 1000,
    "groups": 1000,
    "slowdown": 42.516794061306264
  }
]
```

All four requested-1000-unique workloads favor hoisted over grouped. One sparse one-group workload also favors hoisted marginally. Adaptive selection is a hypothesis, not a validated policy. Synthetic workloads, single construction measurements, no peak memory or linguistic accuracy qualification. Preserve all earlier receipts and negative results. No production default changes.
