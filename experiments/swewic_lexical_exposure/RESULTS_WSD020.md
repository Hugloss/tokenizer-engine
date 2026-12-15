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

## Final canonical source-free qualification

The narrow source-catalog compatibility fix was separately merged as
[PR #107](https://github.com/Hugloss/tokenizer-engine/pull/107),
commit `3c968dcb977ec4de11b174b72e4fe72e9a635ce4`.
It preserves CHARREF001/002 original identities and recognizes the
WSD020 secondary *administrative* family while retaining WSD019
original measured source provenance and rejecting unreviewed
arbitrary new families.

[Final combined exact checkout #49482200430](https://github.com/Hugloss/tokenizer-engine/actions/runs/49482200430)
**SUCCEEDED** on code commit
`d6f9bd42598668a8c2b41316177bef46f4d8454c`,
with no publisher source access, inference or model refit.
Original WSD019 source/receipt + canonical WSD020 alias and
tamper controls **21/21 PASS**; lexical surface/Unicode/source tests
**14/14 per seed 0 and 123**, prior WSD014 original receipt audit
**10/10** and WSD005 preflight **11/11**, updated strict research
ledger **60/60**, **80/80 reviewed research directories**, and
**585/585 standard-library repository tests** with zero failures,
errors or skips. Three optional PyTorch-dependent modules were
**not executed**, not mislabeled as qualified.

Two earlier post-integration failures were preserved:
[#49480125519](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480125519)
found a temporary administrative auditor's literal JSON `true`
inserted as Python code; it was corrected to parse the original
JSON without modifying original source/receipt.
[#49480199892](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480199892)
passed all 21 source/alias tests but detected the independently
merged CHARREF source-catalog naming incompatibility that PR #107
resolved. No change to the original 1,500 observation flags or the
original full SHA256. The short branch-only workflow was deleted
after the final green qualification.
