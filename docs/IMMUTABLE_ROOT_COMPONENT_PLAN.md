# EXP050 — opt-in immutable cohort snapshot (source contract review)

Starting source: exact GitHub main `78083066e0fcfc42264d426b39ba856d2ac8bffe` (2026-12-14).

## Post-merge bug: a frozen dataclass contains mutable maps

`experiments/real_swedish/preflight.SplitAudit` is a frozen dataclass,
but `cohorts` and the nested `cohort_formation_counts` are ordinary
mutable dictionaries. The opt-in EXP050 `RootComponentPlan.audit` reuses
this historical type without copying it. A caller could accidentally
replace `cohorts["train"]` with `cohorts["test"]` after certification.
EXP008's unchanged `certify_training_teacher_ids` then treats former
test source IDs as training IDs. This is post-certification **state drift**,
not a demonstrated wrong initial root split.

## Proposed nonconflicting fix

Add a separate, explicitly requested factory
`prepare_frozen_root_component_plan(words, aliases=(), ...)` to
`experiments/root_component_split/frozen_plan.py`.
It calls the original EXP050 `certify_connected_components` **once**,
then copies its original `SplitAudit` and freezes both its cohort map
and the nested formation-count maps. Keep all original certified
`AuditedWord` tuples, immutable `RootComponentEvidence` records,
source IDs, literal source-manifest SHA256 and original qualification
flags unchanged. The returned `FrozenRootComponentPlan` contains no
mutable reference to the original EXP050 `RootComponentPlan`.

A small `FrozenEvidenceMap(dict)` subtype preserves dictionary equality,
JSON visibility, `dataclasses.asdict`, pickle compatibility and the
existing EXP008 teacher/shared-training exposure functions, while
rejecting ordinary mutation methods on **both** map levels.
It is for **accidental mutation resistance**, NOT adversarial
tamper-proofing (a hostile Python caller can still invoke base `dict`
methods). The source hash is an identity record, not source authentication.

## Frozen correctness and negative controls

- The frozen plan has every source/root component and exact
  manifest/cohort/result/qualification value equal to the original
  `certify_connected_components` for both EXP050 archived toy arms.
- A deliberately mutated historical plan admits a test word through
  the pre-existing train-only teacher gate; the new frozen plan refuses
  ordinary mutation and still rejects that test ID.
- Direct and nested mutation operations `[]=, |=, update, pop,
  popitem, clear, setdefault, del` reject. Aliases held by the input
  source cannot mutate retained tuples.
- Snapshot supports `dataclasses.asdict`, JSON, pickle round trips
  and immutable top-level dataclass fields.
- Original EXP050 and EXP008 modules' Git blobs, historical receipts,
  measured code and all previous tests **remain byte-for-byte unchanged**.
- Two hash seeds, full root/EXP050/EXP008 parity controls and
  standard-library suite; named optional PyTorch tests reported as not
  run. No new performance benchmark, training, corpus acquisition or
  real Swedish accuracy claim.

Use short branch-only CI if necessary; remove after verification.
