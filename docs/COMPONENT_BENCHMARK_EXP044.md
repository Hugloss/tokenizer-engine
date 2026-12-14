# EXP044 component benchmark — failed incremental optimization

**Category: rejected Python lexical DP optimization.** Measured source
[#49384143887](https://github.com/Hugloss/tokenizer-engine/actions/runs/49384143887)
on exact Git checkout `b1c3f8d5cedc30a5e897e0235e835a04751c29bf`. CPython 3.11.18, 2 CPU cores [0,1],
hash seed 0, nine paired rounds and **27 complete original pairs**.

| 64-word frozen arm | EXP039 ordered | Experimental score floor | Increment |
|---|---:|---:|---:|
| Sparse | 1.920845 ms | 1.916695 ms | **1.0022×** |
| Dense | 202.548064 ms | 196.690120 ms | **1.0298× — under 1.05 gate** |
| Distinct | 6.234160 ms | 6.293643 ms | **0.9905× regression** |

There is a reduction in dense comparison-key work (970→849 for one source
word), but this is not sufficient for the required end-to-end improvement.
Candidate code was **not merged** into the library; documented as a
negative with original exact source under
[EXP044](../experiments/exact_score_floor/RESULTS_044.md).
No Swedish segmentation, learned tokenizer or causal LM outcome.
