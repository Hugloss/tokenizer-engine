# Research study-ID collision transparency — source-only compatibility

**Base:** `fc5f54e54ba93675d345fb18f1955a1ace86c9c1`. Documentation/inventory only; no tokenizer, source experiment, raw receipt, publisher file, or model prediction will be modified.

## Why this matters

The repository historically retains four separate numeric EXP collisions, each distinguished by its experiment directory. The new independently frozen [WSD006 pair-feature benchmark PR #36](https://github.com/Hugloss/tokenizer-engine/pull/36) is merged. A parallel [WSD006 train-IDF benchmark PR #37](https://github.com/Hugloss/tokenizer-engine/pull/37) remains open in a **different source directory**. Both froze their protocol ID before modeling; no one should silently renumber original protocols to make the name collision disappear.

The current `numeric_collisions()` public API reports only `EXP###`, so even after both branches merge an independent consumer may not see WSD duplicate identities. Experiment **directory path** is already the canonical study identity; all lineage and receipts must remain separately anchored.

## Target/source contract

- Add public pure `study_id_collisions(studies: tuple[StudyRecord,...])` returning stable sorted `{study_id: (canonical_directory_paths,...)}` for **both** EXP and WSD collisions. It must use only caller-owned already scanned immutable study records, **never** an extra filesystem traversal, cache or hidden registry.
- Keep existing `numeric_collisions` output and existing `inventory()['numeric_collisions']` contract unchanged. Add one backward-compatible `inventory()['study_id_collisions']` output; print WSD-specific collisions without duplicating already reported EXP lines.
- Reject invalid/non-study records explicitly if asked to derive collisions from fabricated items; stable sorting and exact source keys. Do not equate different protocols, model outcomes or source rights on matching labels.
- Regression controls: historical four EXP collisions unchanged; synthetic two-directory WSD006 collision surfaced with complete original path identities; one WSD006 directory alone reports no collision; different numbered WSD studies have no collision; public helper must not call `Path.rglob` or reopen publisher files.
- Tests: source-only 2 CPU cores and two hash seeds; no hosted heavy actions. Temporary targeted workflow removed after successful verification. All negative findings preserved.

When PR #37 is independently qualified and merged, the new API will surface the historical collision automatically without renaming any prior protocol. This change itself makes **no claim** about real Swedish model accuracy.
