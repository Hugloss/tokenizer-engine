# EXP050 — Root-cooccurrence component split improves toy holdout retention

**Status: completed source-neutral structural feasibility experiment.**
The study does **not** contain the CoDeRooMor dataset, a new Swedish gold
score, tokenizer fits, a model-quality claim or a CPU speedup.

[Preregistered EXP050 protocol](PROTOCOL_050.md) was committed at
`bf1659d999b7783a025274d190d1fdf7d89ac1a8` before source code,
toy data or outcome. The exact original comparison ran from GitHub
checkout `421c4615d2abd247b787fdf7b71cc7b37e09baba`
([successful workflow #49398406007](https://github.com/Hugloss/tokenizer-engine/actions/runs/49398406007)),
CPython 3.11.18.

The two original arms reuse the **same 360 source-neutral, newly authored
fictional records per arm** for original EXP008 `certify()` and opt-in
`certify_connected_components()`. A fixed new hash salt assigns whole
connected root-family graphs to 65/15/20 train/validation/test bins.
Both methods share the exact same **input-manifest SHA-256 per arm**.
No original publisher CSV, private learning-bank rows, copied data or
generated synthetic text claimed as independent Swedish gold.

## Arm 1: 240 independent two-root toy compounds + 120 root controls

| Fixed measurement | Original EXP008 root-by-root | EXP050 connected components |
| --- | ---: | ---: |
| Input original word rows | 360 | 360 |
| Retained unique word surfaces | **244** | **360** |
| Source rows excluded | 116 (all cross-bucket roots) | **0** |
| Test compounds | 7 | **42** |
| Test root controls | 19 | 20 |
| Validation compounds | 4 | **40** |
| Train compounds | 113 | **158** |
| Distinct canonical root families | 600 | 600 |
| Strict-root split qualified (test compound>=25, controls>=10, train/validation>0, no giant) | **NO** | **YES** |

The original fixed hash excludes **116/240** authored compound forms
because their independently assigned two root families disagree.
The new graph method keeps every coherent word while maintaining
**zero overlapping canonical roots and zero surface leaks across cohorts**.

The connected split has exactly **360 components**, one original word
per component, the largest covering **1/360 = 0.278%** of eligible
surfaces. It retains **116 more unique word surfaces** (+32.22 percentage
points of the full 360-word input), and test compound support rises from
**7 to 42**. This changes the **evaluation population**: models trained
and evaluated with these two splitting designs cannot be compared as
matched same-test-set morphological accuracy.

## Arm 2: one intentionally connected 240-compound chain + 120 controls

| Fixed measurement | Original EXP008 | EXP050 |
| --- | ---: | ---: |
| Retained original unique surfaces | 233 | **360** |
| Original source rows excluded | 127 cross-bucket roots | **0** |
| Connected root components | Not part of baseline API | **121** |
| Largest connected component | Not part of baseline API | **240 words** |
| Largest share of eligible surfaces | Not applicable | **66.67%** |
| Validation compounds | 2 | **0** |
| Test compounds | 5 | **0** |
| Root-control test count | 19 | 20 |
| Strict-root split qualified | **NO** | **NO, giant component** |

All 240 compounds connect transitively through 241 shared root identities.
Assigning the entire giant component to one bucket is a valid **leakage
prevention property**, but does not permit a useful held-out morphology
evaluation. EXP050 raises the **>50%** giant-component warning and
returns `strict_root_qualified=False` rather than claiming success.
Retained-data totals alone must never pass the qualification gate.

## Public reusable source evidence

The experiment exposes `RootComponentEvidence` with a canonical-root
component representative, exact reviewed root IDs, all original source
IDs and assigned cohort. Its `RootComponentPlan` exposes the full
historical `SplitAudit`, cohort root counts, retention, exclusions and
giant signal. Explicit reviewed allomorph aliases are handled by the
original EXP008 `family_map` before graph construction. Training-only
teacher and shared-text exposure gates still operate on `plan.audit`
without modifications.

## Correctness, source identity and limits

The initial source checkout passed **10/10 EXP050 controls under each
hash seed 0 and 123** and **29/29 historical EXP008 preflight tests**.
Tests cover contradictory duplicates, aliases, byte-exact Unicode,
invalid combining-mark boundaries, malformed IDs and formation,
root-family disjointness, source-ID conservation, order-invariance,
giant graphs and teacher/test leakage.

[Original receipt](receipt_050.json) is source-pinned to exact Git
checkout `421c4615d2abd247b787fdf7b71cc7b37e09baba` with original SHA-256
`19a52f425294db7523dc63d2833f59a214e7114e8e72d72776e23b9f7e9ad76c`.
The [independent auditor](audit.py) rederives both methods and all
original cohort counts from the frozen source, verifies word/cohort
assignment digests, graph/root disjointness, all original input-manifest
identities, source Git blobs and the negative giant-component outcome.
No original experiment receipts, EXP008 code, or trained tokenizer
implementation was modified.

**Limitations:** This uses artificial independent roots and one
artificial giant chain, not the unknown connectedness distribution of
CoDeRooMor or arbitrary Swedish. Graph construction inspects all
reviewed root memberships before cohort assignment (transductive
*partition design*), never prediction-time root gold. Real corpora may
have enormous connected components, class imbalances, ambiguous roots
and insufficient eligible validation/test counts. Strict-root generalization
is not automatically feasible just because toy components can be
assigned. Original source acquisition, rights, morphology parsing,
model training and held-out boundary F1 remain blocked until the
independent data-index/acquisition gates clear.

This structural research does **not** establish better learned
tokenizer quality, compound semantic understanding, shorter subword
tokenization, language-model loss, generative inference latency or
real Swedish boundary accuracy. Keep EXP008 and this new method as
separate explicitly selected evaluation policies.

## Additional source-identical completed run and evidence inventory repair

[Amendment 01](AMENDMENT_050_01.md) records the second, incidental,
unplanned exact-checkout run #49399143452. Its original complete
[JSON receipt](replay_050_01.json) preserves all structural output
counts, source hashes and negative giant outcomes. All results match
the primary original; no source rows, model outputs or accuracy claims
were added or pooled. The first combined archive-only CI failed on an
unreviewed **separately merged EXP049** inventory entry after the
EXP050 original auditors and focused tests passed. This failure is
retained and the missing editorial review is addressed separately.

## Final exact-checkout qualification and cleanup

[Combined latest-main original audit #49400224087](https://github.com/Hugloss/tokenizer-engine/actions/runs/49400224087)
**SUCCEEDED** after reconciling separately merged contextual framing,
phrase expansion and public semantic benchmark work. Independent original
receipt/corruption tests **13/13**, incidental complete-source replay
tests **6/6**, new EXP050 tests **10/10 at each hash seed 0 and 123**,
unchanged EXP008 historical tests **29/29**, research-ledger tests
**54/54**, and the standard-library package suite **390/390** with
**zero failures, errors or skips**. The research navigator identified
**59/59 reviewed study directories**, including the negative,
independent EXP049 and source-neutral WSD008/009 families.

The three explicitly optional PyTorch-dependent test modules were
**not executed**, not mislabeled as qualified. This final verification
performed **no new structural experiment**, did not access original
CoDeRooMor, edit the original receipts, or claim any new model accuracy.
The temporary GitHub Actions workflow was **deleted after** this green
audit; no recurring hosted job was added. Both EXP008 and EXP050
source-neutral split policies remain available, separately selected.

## Final current-main qualification — WSD011 joined without changing EXP050

[Original checkout verification #49400863734](https://github.com/Hugloss/tokenizer-engine/actions/runs/49400863734)
**SUCCEEDED** after independently merged WSD011 source-sense alignment
was incorporated. Original EXP050 source and receipt/corruption controls
**13/13**, incidental complete-source replay **6/6**, both new
EXP050 hash-seed suites **10/10 each**, historical EXP008 **29/29**,
research catalog **54/54**, and the standard-library package suite
**400/400**, **zero failures/errors/skips**, all passed. Exactly
**60/60 reviewed research directories** were visible. Three optional
PyTorch-only test modules were **not run** on the lightweight checkout,
not represented as fully qualified neural compatibility.

This final integrated verification generated **no additional
experimental fixtures or timing trials**, changed **no** original
CoDeRooMor source claims, original input manifest, graph salting,
cohort metrics or archived receipt bytes. Historical EXP008 and newly
introduced EXP050 remain distinct, explicit evaluation policies.
The temporary qualification workflow was deleted after success,
leaving no recurring GitHub Actions cost.
