# EXP050 Amendment 01 — complete incidental source-identical replay

This is **post-measurement evidence preservation**, not a new selected
preregistered trial or a change to the original experiment. Committing
the original receipt before disabling the one-time GitHub Actions
workflow triggered a second complete test and structural comparison.

[Incidental successful run #49399143452](https://github.com/Hugloss/tokenizer-engine/actions/runs/49399143452)
used exact checkout `16c9f5a591db189c766be9b80c647db2f715c928`,
whose source-neutral component implementation, original fixture source
and historical EXP008 implementation hashes are identical to the
preregistered primary timed checkout. The run again passed **10/10**
EXP050 tests at each of hash seeds 0/123 plus **29/29** unchanged EXP008
source-neutral preflight tests.

All **original deterministic comparison rows, cohort counts,
component/root/word assignment digests and qualification flags** matched
the primary receipt exactly. The new complete original JSON is
archived byte-for-byte as [replay_050_01.json](replay_050_01.json),
SHA-256 `df3889e9dbf8c9569fcb64d3850630a1f38335c9f88a7531a44008ddecac4aae`, separately checked by
[audit_replay.py](audit_replay.py) and [test_audit_replay.py](test_audit_replay.py).

Since there was **no timing benchmark, no model fit, no independent
publisher annotations and no new gold**, this additional run simply
reproduces the same structural results. Do not present it as a new
statistical sample or pool support counts. Its original checkout and
failure/qualification gates remain independently inspectable.

The first subsequent archive-only verification run
[#49399296299](https://github.com/Hugloss/tokenizer-engine/actions/runs/49399296299)
passed the original receipt audit and all new/old focused controls, but
failed the repository-wide `--require-reviewed` step due to the
**independent, already-merged EXP049** research directory lacking an
editorial review entry. EXP049's original benchmark and negative
results are unchanged. The review-registry gap is corrected separately
in this PR before final integrated acceptance.
