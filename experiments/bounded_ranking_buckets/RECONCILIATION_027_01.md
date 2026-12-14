# EXP027 — Independent concurrent-main post-review (2026-12-14)

The opt-in bounded lexical DP originally qualified on parent
`39767b5cb24be22bf0c4b0438ef42d885e1c68d0`. During finalization,
another agent independently merged WSD006 into `main` at
`2da947d332163d4883c23708a8301a70a8752746`. The WSD006 merge
updated README, the research review, and added publisher-rights-controlled
Swedish contextual baselines. It did **not** change
`src/tokenizer_engine/compounds.py` or the new
`src/tokenizer_engine/bounded_compounds.py`. A follow-on WSD007 PR #44
remained open and was not modified.

## Exact combined-tree qualification

A temporary GitHub Actions workflow checked out the EXP027 PR branch with
full history, fetched the latest `main`, and performed an **actual local
`git merge --no-edit origin/main`**. The resulting in-memory combined Git
tree was independently qualified rather than presuming the earlier source
checkout covered new concurrent evidence.

- [Successful exact merged-checkout verification](https://github.com/Hugloss/tokenizer-engine/actions/runs/49322164523):
  Python 3.11, two CPU cores [0,1], hash seeds 0 and 123.
- **8/8 opt-in tests, 38/38 existing compound tests and 10/10 independent
  receipt corruption tests per hash seed**: 112/112 passing executions.
- Both original 90-sample benchmark receipts accepted independently, with
  their source commit/blob SHA256 identities unchanged and full 1,096
  output comparisons each.
- The combined research inventory passed `--require-reviewed` with
  **34 studies, 36 evidence families and zero unreviewed studies**.
  Both distinct original WSD006 evidence directories
  `experiments/swewic_context_baselines` and
  `experiments/swewic_prediction` remain enumerated as an intentional
  duplicate study ID rather than overwritten.
- The [first combined-state run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49322108308)
  failed **only its new temporary JSON inspection script** because it used
  `records[].path` instead of the documented `records[].key`.
  All application unit tests and the receipt auditor passed before that
  assertion. The verification script was corrected and the successful
  combined-state run repeated. The failure is preserved.

The temporary workflow was removed before merge. This combined-state
qualification is separate from the full EXP027 initial qualification
([126/126 tests](https://github.com/Hugloss/tokenizer-engine/actions/runs/49321642503)).
Neither benchmark results nor unfavorable workload timings were changed
during the compatibility repair.

**Merge decision:** Eligible to merge the opt-in subclass only. The default
lexical analyzer must remain source-identical and no real Swedish or
generative-quality claim follows from synthetic component measurements.
