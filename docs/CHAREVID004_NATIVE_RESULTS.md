# CHAREVID004 native results

Run 50127043708; raw receipt experiments/indexed_char_evidence/native_memory_run_50127043708.json, blob 6ce7febf185f1ca6a975bf15ebb549d19bc709e5. 20 workloads, 640 query timings, 240 repeated build timings, 40 build and 60 query allocation peaks. Correctness passed; 80 medians independently recalculated, 0 mismatches.

Sum of query medians ns: ordinary 1230651172, indexed 431123273.5, hoisted 347714703, grouped 204540565. Sum of repeated construction medians ns: indexed 160477249.5, grouped 125972649. Sum of traced build peaks bytes: indexed 47596896, grouped 44468692. Query peaks: indexed 18087328, hoisted 18079048, grouped 13113224.

Grouped versus hoisted non-winning workloads:
```json
[
  {
    "seed": 291,
    "alphabet": "ab",
    "groups": 991,
    "slowdown": 7.973602139517211
  },
  {
    "seed": 291,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 250,
    "slowdown": 9.863802242346576
  },
  {
    "seed": 291,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 500,
    "slowdown": 19.943017075663416
  },
  {
    "seed": 291,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 750,
    "slowdown": 38.86842017671655
  },
  {
    "seed": 291,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 1000,
    "slowdown": 42.93075559015613
  },
  {
    "seed": 292,
    "alphabet": "ab",
    "groups": 977,
    "slowdown": 7.408094131408305
  },
  {
    "seed": 292,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 250,
    "slowdown": 7.218290011917405
  },
  {
    "seed": 292,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 500,
    "slowdown": 23.715623649111215
  },
  {
    "seed": 292,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 750,
    "slowdown": 57.610100145058496
  },
  {
    "seed": 292,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "groups": 1000,
    "slowdown": 32.98276854236229
  }
]
```

Dense workloads favor grouping through requested 750 unique sets; sparse workloads favor grouping only at requested 25 in this experiment. Duplication alone is insufficient. Adaptive policy requires independent validation. Tracemalloc peaks are incremental Python allocations, not RSS; one observation per workload/strategy. Synthetic data only. No default changes. Preserve all negative results.
