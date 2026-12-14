# EXP046 Amendment 01 — incidental completed original replay

This document is **post-measurement evidence preservation**, not a change to
the original preregistered hypothesis, fixture, acceptance gate or selected
primary run.

Committing the first exact-source timing receipt while the temporary
branch-only workflow was still active automatically triggered an additional
complete benchmark run at commit
`caff42efde1bd73540d4a0d897df220f34acc1f5`.
[Incidental successful run #49386328053](https://github.com/Hugloss/tokenizer-engine/actions/runs/49386328053)
completed *all* original tests and **27 more raw paired observations**.
The frozen measured scoring, test and benchmark source blobs and three cohort
SHA256 values are identical to the official primary run. Only evidence
files were newly added between the two runs.

Every additional observation is archived unmodified in
[receipt_046_replay1.json](receipt_046_replay1.json), complete receipt SHA256
`0f6258fe95865e6818f5a7ec9e7cca33d012c75a4e611a00af3335919adf94f2`, with separate independent
[audit_replay.py](audit_replay.py) and corruption controls. The original
[receipt_046.json](receipt_046.json) is byte-for-byte unchanged.

| Frozen arm | Primary observed ratio | Incidental observed ratio |
| --- | ---: | ---: |
| Sparse mixed | **0.9636× regression** | **0.9880× regression** |
| Dense repeated | **1.8880×** | **1.8337×** |
| Distinct frequencies | **1.0065×** | **1.0268×** |

**Do not pool these two runs**, select one favorable median or claim a
second independent preregistered trial. Primary EXP046 acceptance and sparse
default-rejection decisions remain unchanged. The temporary workflow was
switched to **archival audit only** after this run; subsequent evidence
commits do not start fresh timing trials.
