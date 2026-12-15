# WSD020 — Real Swedish exact surface-exposure error audit

**Negative/diagnostic-only, original source-measured WSD019,
administratively renumbered to WSD020.**

All original research details, full cohort/stratum tables, scientific
limits, original source hashes and failure chronology are in
[RESULTS_WSD019.md](RESULTS_WSD019.md).

The one original publisher source run
[#49478864550](https://github.com/Hugloss/tokenizer-engine/actions/runs/49478864550)
produced exactly the committed
[receipt_WSD019.json](receipt_WSD019.json), SHA256
`f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7`,
at source code commit `4751ef7ac2458779da0144ba7bf0d3f11fb3bfee`.

- 4,486 original TRAIN, 500 original DEV and 1,000 original TEST,
  999 previously defined clean TEST.
- **552/999** original clean TEST pairs had neither exact normalized
  original focal spelling in TRAIN; **302/999** had both, **145/999** one.
- Original frozen WSD014 char-context and word-context correct
  decisions by train exposure: both **178 vs 172**, one **84 vs 77**,
  neither **307 vs 293**; no model refit, original total
  **569 vs 542** on same 999 cases.
- Different observed focal spellings: **547/999** source pairs;
  original word correct **292**, char correct **316**, net **+24**.
  Same observed spelling: **452** pairs, net **+3**. The char model
  encodes only *surrounding context*, not the focal spelling itself.
- No new source- or lemma-disjoint Swedish model evaluation, no
  synonym/compound/metaphor interpretation claim and no production
  model promotion. Original TEST labels had already been inspected
  in prior WSD006/007/014/015/018.

The original WSD019-labeled source-exposure protocol and receipt are
never reclassified as the unrelated [source-gap WSD019
PR #104](https://github.com/Hugloss/tokenizer-engine/pull/104).
Read [Amendment 01](AMENDMENT_WSD020_01.md) for full provenance.

The original source-level analysis and no-publisher arithmetic audit
remain separately verifiable; the WSD020 wrapper receipt certifies
that no source/result bytes were relabeled or recomputed.
