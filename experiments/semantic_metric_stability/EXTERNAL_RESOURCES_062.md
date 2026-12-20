# EXP062 external evidence requirements

The original review inspected descriptions only. It did not download or
checksum artifacts. Use the existing `data-index` register for Swedish
fastText editions, SALDO lineage, locators, attribution and rights evidence.
Keep text distributions separate from binary models, and semantic relations
separate from morphology. Resolve overlap before claiming independent evidence.

For an approved local input from `data-acquisition`, bind the experiment to
the acquisition receipt and confirm task permission. Extract exact matches
for the frozen vocabulary. Record missing keys, normalization collisions
and the extraction revision. Revision 2 checks the raw digest in the same
pass as parsing, including compressed input. Release no vectors on mismatch.

The [comparison protocol](SEMANTIC_EVIDENCE_PROTOCOL.md) keeps inferred
subword vectors separate. Preserve failed attempts and negative outcomes.
