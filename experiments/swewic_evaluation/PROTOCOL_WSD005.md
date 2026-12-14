# WSD005 — Swedish Word-in-Context: source-gated evaluation contract

**Preregistration before publisher-byte acquisition, parser implementation,
tests, model fitting or score calculation.** Distinct from EXP008
(CoDeRooMor *morphological segmentation*, not contextual word meaning).
This study is a new schema/measurement track, not a renumbering of EXP008.

## Publisher and dataset identity

**SweWiC 2.0**, Bouma (2023), Språkbanken Text,
DOI https://doi.org/10.23695/cxtk-xe95,
https://sprakbanken.se/en/resources/swewic .
Publisher-hosted ZIP:
`https://svn.spraakbanken.gu.se/sb-arkiv/pub/swewic/2.0/swewic.zip`.

Publisher specifies 4,486 train pairs, 500 development pairs and 1,000
held-out test pairs; training examples come from Wiktionary and
development/test from SALDO-linked resources. Label is pairwise **same
contextual sense?** Boolean, not a per-occurrence sense ID.
Source JSONL fields as publisher describes: `first.context`, `first.word`
(`text`, `start`, `stop`), `second` similarly, `label`; optional
publisher metadata must **not** enter model features. Offsets are **NFKC
normalized Unicode codepoint indices, zero-based half-open**, not UTF-8 byte
positions; do not silently NFC-normalize source sentences in-place.
Original ZIP SHA256, CSV/JSONL member names, byte encodings and row-wise
record schemas are unverified until the original bytes are acquired.
Test/development rights: CC BY 4.0; entire training/dev/test package:
CC BY-SA 4.0; attribute publisher, obey original dataset notices.
No corpus originals, per-example sentences, secrets, or model weights
committed to the tokenizer-engine public repository.

## Preregistered gate and evaluation

1. **Acquire source** with pinned URL and source ZIP SHA256; if acquisition
   fails, record a blocked attempt, never fabricate a checksum or rows.
   Verify member names, UTF-8 strict decoding and legal/credit notices
   before lifting the source gate; do not guess archive member paths.
2. **Schema-only preflight** must parse publisher-described JSONL from
   caller-supplied bytes and independently verify expected SHA256 and
   exact source and UTF-8 offset identities. Reject malformed JSON,
   duplicate object keys, non-finite numerics, Unicode surrogates, invalid
   half-open bounds and wrong focus text. Bound inputs by byte/line caps.
   Do not automatically rewrite source strings or consume metadata as
   model input.
3. **Dataset-wide audit** before any fit: fixed per-split 4486/500/1000
   and balanced label totals 2243/250/500, respectively. Missing,
   duplicate, or unexpectedly named members block promotion. Record
   exact publisher ZIP/member SHA256 once inspected.
4. **No heldout test influence:** training use train only, cutoff/model
   selection use development only. No test tuning, no forbidden SALDO or
   Wiktionary annotation-side knowledge as features. Report all records
   including model abstentions.
5. **Task-neutral pairwise adapter:** compare two context-bound existing
   `RoutedDecision` sense IDs from a **common explicit inventory**;
   abstain if either choice abstains. Do not equate named sense IDs
   between incompatible taxonomies. `same/different` gold does not
   identify the correct sense, permit synonyms, or train WSD002's sense
   model on its own.
6. **Frozen metrics:** report pairwise accuracy among selected, overall
   coverage, errors on all test cases, abstentions, negative/positive
   strata and an all-test-denominator count. Also report majority-class
   50% baseline and intervals; an all-abstaining model is not a success.
   If a comparable sense inventory cannot be established, mark semantic
   scoring **blocked** rather than inserting a misleading heuristic.
7. For claim-worthy model comparison, group by focus lemmas/surfaces
   and source domains; record overlaps/disjointness and optional
   separately qualified test cohorts. Publisher-provided train/dev/test
   is not guaranteed lemma- or source-disjoint by name alone.

## Verification levels

- **Level 0:** publisher metadata only, original ZIP/JSONL not acquired.
  Schema and pair adapter tested only on synthetic literal fixtures.
- **Level 1:** source SHA/member identities, all rows/offsets and split
  labels audited; still no real model prediction.
- **Level 2:** frozen real Swedish predictions, rights review, model/source
  digests and legal split qualifications, no test-cohort tuning.
- **Level 3:** independently rerun/checked improvements over baseline,
  uncertainty and shift/error strata.

Never promote an implementation-level correctness check into a Level 2/3
semantic result. The failed/blocked acquisition attempt is part of the
research record. Standard two-core local verification; short hosted CI
checks only, no heavy GPU or training job.
