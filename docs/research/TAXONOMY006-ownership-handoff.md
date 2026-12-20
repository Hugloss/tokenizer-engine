# TAXONOMY006 — Ownership handoff

This handoff supersedes implementation proposals in TAXONOMY001–005.
Preserve those notes as dated research, including access failures. Keep
source identifiers, private revisions and artifact selection with their owners.

- `data-index` maintains the source register, editions and rights evidence.
  Reuse existing financial, classification and tokenization records.
- `data-acquisition` owns authorized retrieval, external original storage
  and receipts. A proposed source change cannot serve as an approved pin.
- `tokenizer-engine` consumes admitted local linguistic evidence through
  existing APIs. Preserve raw labels and typed SKOS edges separately from
  inferred lexical relationships. Reuse the [compound analyzer](TAXONOMY009-compound-consumer-audit.md).
- `classification-engine` owns classification XBRL interpretation, mappings
  and predictions. EvalShot owns independent evaluation.
- `ml-data-engine` designs shared evidence contracts. Require compatible
  needs from two independent consumers before extracting a shared interface.

Before real use, require a reviewed merged index revision, path and digest,
a matching verified local original and receipt, independent task permission
and consumer tests. See [admission cases](TAXONOMY008-consumer-admission-boundary.md).
The original review established no acquisition permission or cutover.
