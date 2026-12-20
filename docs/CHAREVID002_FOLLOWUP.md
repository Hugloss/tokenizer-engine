# CHAREVID002 follow-up backlog

Native correctness: https://github.com/Hugloss/tokenizer-engine/actions/runs/50083422091 (20/20 focused executions; 36,252 oracle score comparisons derived from test loops across two hash seeds).
Native benchmark: https://github.com/Hugloss/tokenizer-engine/actions/runs/50083961948; raw receipt in experiments/indexed_char_evidence/native_grouped_run_50083961948.json. See CHAREVID002_NATIVE_POST_REVIEW.md for limitations and negative round.

Pending, not implemented or qualified:
- Isolate hoisted weight lookup from grouping in a four-way comparison.
- Investigate sparse comparison snapshots.
- Measure peak construction and query memory.
- Repeat construction timings with balanced order.
- Evaluate real Swedish compound workloads; distinguish accuracy from speed.
- Investigate adaptive index selection only after measurements.
- Repeat final verification, audit and mergeability check before merge. No default promotion based solely on synthetic speedups.

Historical negative results must remain preserved. Use two CPU cores and bounded CI consumption.
