# CHAREVID002 native post-review

Receipt: native_grouped_run_50083961948.json, blob 0dc44c86c2dee7f4f5eda3cdad62c994fa647477. Native run 50083961948.

Grouped wins 16/16 workload medians and 143/144 individual indexed comparisons. Non-winning rounds (zero-based round index):

```json
[
  {
    "seed": 185,
    "alphabet": "abcdefghijklmnopqrstuvwxyzåäö",
    "unique": 1000,
    "round": 8,
    "indexed": 1007023,
    "grouped": 1015983
  }
]
```

Construction sums: indexed 115409692 ns; grouped 67927305 ns. Single build per workload, not repeated. Query median sums: ordinary 843362647 ns; indexed 306962732 ns; grouped 90734167 ns. Aggregate 9.29487x versus ordinary, 3.38310x versus indexed. Synthetic workloads only; no linguistic accuracy claim. Grouping and weight lookup hoisting are confounded. Peak memory and repeated construction remain pending. Preserve earlier negative results; no default promotion.
