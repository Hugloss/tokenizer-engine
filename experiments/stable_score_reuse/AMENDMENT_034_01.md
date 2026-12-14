# AMENDMENT 034-01 — Post-run raw timing integrity

**Date:** 2026-12-14. This is post-measurement, **not preregistered new timing
or an amendment to the frozen original outcome**.

The independent archived-receipt auditor correctly checked all 27 original
paired entries for presence/type/order and recomputed medians, but its
`test_nonmedian_raw_timing_corruption_rejected` control uncovered an actual
failure: a modified nonmedian raw entry could leave its median unchanged.
The failure was verified on the exact GitHub checkout in CI run
https://github.com/Hugloss/tokenizer-engine/actions/runs/49371720812 .

**Correction:** Archive an additional, separate nine-per-arm list of CRC32
checksums computed from the untouched completed original receipt. Each digest
covers the canonical ASCII sequence
`<arm>|<round>|<comma-joined order>|<default ns>|<reuse ns>\\n`.
The auditor now validates every original timing row against this manifest,
in addition to all original median arithmetic. This catches accidental or
unrecorded raw-sample changes, including nonmedian entries; CRC32 is **not**
cryptographic proof of a trusted publisher or protection against simultaneous
modification of both receipt and manifest.

**Historical integrity:** The original `receipt_034.json` data and medians
have not been modified. The new digests are computed *after* original timing,
labeled as such, and verified in a separate acceptance cycle. Any further
incomplete/failed audit attempts remain part of the evidence. No model or
production performance claim is upgraded.
