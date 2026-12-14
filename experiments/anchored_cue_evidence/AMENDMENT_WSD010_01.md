# WSD010 — Administrative identifier correction (no experimental retuning)

This independent semantic-cue experiment was preregistered and implemented
under the **original identifier EXP050** before unrelated concurrent
experimental PRs were observed. Its canonical identity is the
repository path `experiments/anchored_cue_evidence`; its *public
reported study identifier* is now **WSD010**.

- Original preregistered `PROTOCOL_050.md` first committed at
  `e6d8c6484f5585e42943ee5dc19e4461c030d099`, prior to any
  implementation or evaluation.
- The 29 entirely authored reviewed cue declarations were frozen at
  `248a5bc629d2a991de913c8021a3b62f739d70f7`.
- The 44 separately worded, authored source-occurrence labels were
  frozen at `2baa4260a7618c72170b614ed7b4ade36e8fc01a`.
- The original two-hash-seed qualification first completed
  successfully on **actual source checkout**
  `6b851bb1efd128f96e57078e67e0241f829adef1`,
  [GitHub Actions #49398352925](https://github.com/Hugloss/tokenizer-engine/actions/runs/49398352925).
- The original exact 44-occurrence output fingerprint, identically
  observed in both seeded runs, is
  `9d909a3260445b9b0527e4bb20e2a64dc2220b51d6ee7bdb8b4d36eab8257d7d`.

Another concurrently opened independent compound-root experiment,
[PR #75](https://github.com/Hugloss/tokenizer-engine/pull/75), has
already used EXP050; the separately developed full-phrase rewrite
work in [PR #77](https://github.com/Hugloss/tokenizer-engine/pull/77)
has claimed WSD009. We therefore assign **WSD010** to this distinct,
occurrence-local evidence-provider experiment.

This is an **administrative-only renumbering**. The identical
`rules_050.json`, `cases_050.jsonl`, original benchmark source and
original measured candidate code/thresholds stay frozen. The original
one-line JSON receipt values, including the historic `study:
"EXP050"` and recorded baseline-main field `checkout`, must
**not** be silently altered. The seed 0/123 receipts are now
stored under `receipt_WSD010_seed0.json` and
`receipt_WSD010_seed123.json` with the exact original bytes; the
historical `receipt_050_seed*` path identities remain visible in
earlier Git commits. The original pre-renumber protocol is also
preserved in Git history; its current primary path becomes
`PROTOCOL_WSD010.md`, with exactly the same method and controls.

The independent auditor must pin the *original* source and receipt
hashes, while the registry uses the unique **WSD010** primary study
identifier. Do not treat this correction as a new preregistration,
rerun, additional validation sample, stronger semantic evidence, or
an opportunity to tune away the original two failed digital-file
examples.
