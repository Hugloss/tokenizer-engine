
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
