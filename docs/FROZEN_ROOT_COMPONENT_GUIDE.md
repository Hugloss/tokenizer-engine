
## Optional immutable cohort snapshot (post-merge quality API)

EXP050 returns immutable top-level dataclasses but retains EXP008's
historically mutable `SplitAudit.cohorts` and nested
`SplitAudit.cohort_formation_counts` dictionaries. A caller could
accidentally modify train/test membership after graph certification,
causing a subsequent teacher-ID admission check to inspect a changed
cohort.

Use the separately opted-in
`experiments.root_component_split.frozen_plan.prepare_frozen_root_component_plan`
for **repeated downstream consumers**. It calls the original EXP050
certifier exactly once and preserves every original source ID, component,
cohort result, input-manifest digest, giant-component flag and
qualification result, while making both nested audit maps reject
ordinary mutation operations. The returned `FrozenRootComponentPlan`
remains interoperable with EXP008's
`certify_training_teacher_ids()` and `certify_shared_text_exposure()`;
it also supports JSON `dataclasses.asdict`, pickle and repeated views.

```python
from experiments.root_component_split.frozen_plan import (
    prepare_frozen_root_component_plan,
)
from experiments.real_swedish.preflight import certify_training_teacher_ids

frozen = prepare_frozen_root_component_plan(
    reviewed_words, min_compounds=25, min_controls=10,
)
assert frozen.audit.strict_root_qualified  # Always check actual support
# frozen.audit.cohorts["train"] = ()  # raises TypeError
teacher = certify_training_teacher_ids(
    frozen.audit, tuple(approved_train_original_ids),
)
```

**Trust boundary:** This is a safe object API to prevent **accidental**
post-certification dictionary edits. `FrozenEvidenceMap` is a dict
subtype for backward compatibility, not a cryptographic seal: a malicious
Python caller could bypass its overrides via direct base-dict operations
or forge custom dataclass instances. Do not treat this as proof of
publisher rights, genuine Swedish annotations, security against hostile
code or improved tokenizer/LM quality. Do not modify the historical
EXP008/EXP050 sources or original receipts.

## Independent complete-checkout source and evidence verification

[Original merged-WSD010 exact-checkout run #49402787266](https://github.com/Hugloss/tokenizer-engine/actions/runs/49402787266)
**SUCCEEDED**, after [earlier source check #49402177180](https://github.com/Hugloss/tokenizer-engine/actions/runs/49402177180)
also succeeded before main reconciliation.

- New immutable snapshot/counterexample controls: **7/7** with each
  `PYTHONHASHSEED=0` and `123`; explicitly reproduces old accidental
  train/test reassignment, then proves ordinary map operations cannot
  change the separately frozen audit.
- EXP050 historical original tests **10/10**, EXP008 historical
  source-neutral preflight **29/29**. Original EXP050 source/receipt
  tamper controls **13/13**, original incidental replay **6/6**.
- Read-only research navigator **61 reviewed directories**,
  **54/54 research-ledger tests**.
- Full standard-library package suite **422/422 PASS**, **zero
  failures, errors or skips** across 51 source-only/stdlib test modules.
  The three explicitly optional PyTorch-dependent modules were
  **not installed/executed**, never claimed as a clean neural suite.
- Historical `experiments/root_component_split/component_split.py`
  keeps exact Git blob `6b577a0dffed3c80ddc7b310623dc31f25844660`.
  Historical EXP008 preflight keeps exact blob
  `2ea5924d665572ce461ebed16c95895c77513d60343`.
  EXP050 original receipts, source audits and every historical
  performance/partition result remain unchanged.

This is a post-merge **object integrity hardening** task, not a
trained-model result or new component performance study. The short
temporary branch-only GitHub Actions workflow was **deleted** after
successful combined-main qualification, leaving no recurring hosted job.
