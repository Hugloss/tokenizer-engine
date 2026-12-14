# WSD004 — completed frozen synthetic reliability and shift experiment

**Evidence level:** authored numerical pseudo-providers, not Swedish sentences,
licensed lexical senses, source-disjoint semantic labels or causal tokenizer
performance. Preregistered [protocol](PROTOCOL_WSD004.md); full
[per-case receipt](receipt_WSD004.json) contains all **300 held-out decisions**,
the predeclared policy, training identity, source file blob IDs and CI run ID.

- Exact source tested: `7da8e71136aacf19574774f4db3d45c9c3cb5785` (Python 3.11.18, two available CPU
  cores, no PyTorch requirement, focused **64/64 tests passed**).
- Training uses **400 training-only** cases, unchanged WSD002 optimization.
  The original WSD002 gate cutoff `0.7` is selected on **150 validation-only**
  cases (79 selected, 10 incorrect). WSD004's guard rule is fixed in the
  protocol **before either held-out cohort**; no test/shift tuning.
- The WSD002 pseudo-family `noise` retained its negative learned coefficient;
  provenance/positive-family agreement is checked without changing model
  fitting. No new label annotations were created.

| Frozen 150-case cohort | WSD002 selected / unsafe | WSD002 selected error | WSD004 selected / unsafe | WSD004 selected error |
| --- | ---: | ---: | ---: | ---: |
| Ordinary test | **83 / 15** | 18.07% | **26 / 5** | 19.23% |
| Distribution shift | **66 / 36** | 54.55% | **23 / 3** | 13.04% |

Coverage (accepted / all 150): ordinary **55.33% →
17.33%**; shifted **44.00% →
15.33%**.

## Mixed results and negative evidence

**Ordinary-test negative result:** selected error worsens from **18.07%**
to **19.23%** despite absolute wrong
decisions decreasing 15→5. Coverage falls 83→26. Do not call this better
ordinary-test reliability based only on fewer total mistakes.

**Shifted-test positive *selective* observation:** error among selected drops
from **54.55%** to **13.04%**
and wrong decisions from 36→3, *but* coverage falls from 66 to 23 decisions.
The guarded shifted sample has **95% Wilson interval
4.54%–
32.13%** for selected
error. The upper endpoint exceeds the old 15% desired risk target; this is
**not a statistical safety guarantee**. The ordinary guarded Wilson interval
is 8.51%–
37.88%.

The policy rejected 57 ordinary selected
cases and 43 shifted selected cases for opposing
family evidence. Unchanged learned abstentions remain 67
ordinary and 84 shifted. The results are
conditional on the existing **fictional** family generator; a correlated,
jointly shifted set of providers can all agree incorrectly. No external
publisher data was accessed or shipped.

## Source and replay

- WSD004 module: Git blob `019e1e8d491359d5fbb15a30424c21f040a8be60`.
- Frozen evaluator: Git blob `e5d1b36180dab8ca9a29172bf2bcff681d61a13a`.
- WSD002 original pseudo-evidence fixture: Git blob `2e1361ada4067d326d825dee648db93e90b03e22`.
- No WSD002 test labels were read for training, cutoff choice or guard policy.
- Full original per-case signals remain regenerable from the pinned fixture;
  receipt retains original case IDs, gold labels, confidences, learned choices,
  guarded choices, failure reasons, support/opposition and per-case signal
  SHA-256. No rejected or erroneous cases were discarded.
