# Initial pilot baselines

Source baseline commit: 8b776d60984d8cf232331ea685af8988a1d5503e.
Independent JavaScript reproduction over GitHub-fetched pilot.json and
candidates.json; not native Python execution, not EXP055 replay.
Authored candidate descriptions were written after inspecting the pilot.
No independent gold, timing, training or promotion claim.

| Method | Split | Rows | Correct answerable | Correct abstention | Covered | Wrong covered |
|---|---|---:|---:|---:|---:|---:|
| Abstain | dev | 8 | 0 | 1 | 0 | 0 |
| Abstain | holdout | 12 | 0 | 3 | 0 | 0 |
| Word | dev | 8 | 1 | 1 | 3 | 2 |
| Word | holdout | 12 | 2 | 3 | 4 | 2 |
| Trigram | dev | 8 | 1 | 0 | 7 | 6 |
| Trigram | holdout | 12 | 4 | 0 | 11 | 7 |

Combined correct: 4/20, 7/20, 5/20 respectively. Trigrams recover
more answerable cases but fail every unknown case. Preserve this negative
result. Native Python parity, row-level receipts and two-core replay remain
pending. No default changes. These baselines are additional pilot controls,
not the preregistered EXP055 A–G comparison.
