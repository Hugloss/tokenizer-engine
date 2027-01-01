# Sense-ID cohort freeze v1 (#162)

This offline preflight is source-neutral and uses the existing sense-ID
evaluator and authored receipt, not a second scorer or data catalog. Neither
this document nor a successful run admits a real-data source. The qualified
source, original bytes and independent approval must come from the existing
data-index/data-acquisition workflow. A reviewed exposure inventory must cover
prior development, tune, validation and historical evaluation exposure.

## Freeze before inference

In private storage provide the ordered `SenseIdCase` objects, a canonical
source-document ID per case (full document text, not an arbitrary excerpt),
and the exact candidate sense inventory for the cohort surfaces. Canonical
document and sense IDs must share the same namespace/mapping as the prior
review, including cross-edition aliases. Supply `PriorExposure` containing
canonical prior document IDs, SHA-256s of their exact full texts, surfaces
and sense IDs, and caller-supplied SHA-256 pins of the independently reviewed
source and exposure records. A source review record must refer to the index
commit, catalog artifact, verified original and acquisition receipt, intended
use approval and manual annotation provenance; the exposure review must
document coverage and limitations. This code cannot authenticate them.

Call `prepare_freeze` before inference with a full producer Git SHA and its
finite scalar configuration. It rejects missing axes, overlap by document ID
or exact text, NFC/casefold surface or any candidate sense ID (not only the
gold), inconsistent document identity, duplicate occurrence spans, unlabelled
occurrences, and incomplete or conflicting inventories. All occurrences are
still enumerated by the existing D7 contract. Exact-content comparison is
not paraphrase/near-duplicate detection; source lineage/aliases and completeness
of the review remain independently reviewed responsibilities.

Persist the returned commitment and `freeze_sha256` in a separately trusted,
timestamped record before any prediction. The record binds ordered cohort,
document assignment, full inventory, ordered pseudonymous gold rows and coded
inventory, supplied prior inventory, reviews,
protocol versions, code, configuration, deterministic no-fitting budget and
denominators. The three overlap counts refer only to supplied evidence.
Do not publish publisher-derived digests or IDs unless separately authorized.

## Authored readiness rehearsal

Call `run_frozen_authored` with the original inputs, commitment and externally
pinned digest. It rebuilds and compares the entire commitment before invoking
the predictor. The result remains an authored, non-promotable receipt using
the existing scorer. `audit_frozen_authored` binds it to the trusted
preregistration and independently pinned receipt digest, checks that the
ordered pseudonymous gold rows and coded inventory match the freeze rather
than trusting the claimed cohort digest alone, and relies on the existing
source-free arithmetic auditor. A digest makes changes detectable;
it does not itself establish when a commitment was registered, attest code
execution, guarantee source rights, or prove that prior exposure is complete.

No publisher data, gold run, new metrics, threshold fitting, or production
promotion is authorized by this protocol. A live gold path must still be
reviewed after a source is admitted; neither an authored rehearsal nor a
self-generated source review satisfies #162.
