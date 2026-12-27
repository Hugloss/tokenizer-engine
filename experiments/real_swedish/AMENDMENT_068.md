# EXP068 prospective correction to the fresh confirmation protocol

**Blocked, unrun.** This amendment supersedes the freshness and permission
assumptions of [the original protocol](PROTOCOL_008_FRESH_HELDOUT.md).
A new salt changes assignments but cannot undo earlier exposure.
Keep the existing salt. Reject the entire attempt if a validation or test
word occurs in the exposure inventory. Never keep trying new salts.

## Admission

Before use, independently verify permission for EXP068 and review the
conversion and prior exposure inventory. Keep all files outside Git.
The operator supplies the SHA-256 of that approved record from a trusted
source with `--permission-sha256`. A digest checks identity only. It cannot
authenticate an approver or establish completeness of the inventory.

The JSON object in `--permission-record` requires scope `EXP068`, boolean
`approved` set to true, a named `approver`, ISO approval `date`, and the
`source_id` from the external acquisition receipt. Bind these four files
to their exact bytes through lowercase SHA-256 fields.

| Argument | Record field | Contents |
| --- | --- | --- |
| `--receipt` | `receipt_sha256` | Original acquisition receipt with source ID, SHA-256 and verified length |
| `--original` | `original_sha256` | Original file covered by that receipt |
| `--input` | `input_sha256` | Reviewed, aligned, deduplicated JSONL rows |
| `--exposures` | `exposures_sha256` | Nonempty JSON array of all surfaces previously seen during development, training, selection or evaluation |

The prepared inventory must already resolve or exclude ambiguous annotations
before partitioning. The runner rejects duplicates, non-NFC inputs and
unalignable rows. It requires compounds in every partition. The operator
must track the single authorized attempt across machines and preserve
interruptions. The output path is reserved before fitting.

## Comparison

Select the supervised threshold on validation only. Evaluate the three
frozen arms on the same test inventory. Use the paired word bootstrap
from preflight with seed 8008 and 2,000 replicates for supervised minus
DP macro boundary F1. The metric gate requires both a positive observed
difference and a positive lower 95% bound. Passing that numerical gate
alone does not qualify a study or promote a model.
