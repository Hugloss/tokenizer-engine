# Exact SALDO LMF query projection

This optional standard-library adapter consumes a caller-admitted original
stream, not a downloader or source registry. The exact source edition,
permission, original receipt and source hash stay with the data owner.
Source-independent schema inspection observed one citation representation
and word-form writtenForm/msd pairs per lexical entry. The caller must attest
the exact stream and recheck it after parsing. The adapter inventories all
lexical entry identities and all standalone readings for each globally observed citation and each bounded,
NFKC-casefolded alphabetic query; selection of query forms is for bounded
storage only, not a learned dictionary or train/validation tuning. Two passes
make competing readings of a base independent of other queried surfaces.

A competing entry, nonrepresentable citation/POS, globally duplicated
normalized citation, or unrecognized grammatical feature combination with
no recognized reading abstains. The bounded native analyzer supports
noun/verb/adjective/adverb only. Distinct grammatical variants of the same
entry are not competing lexical identities; preserve one deterministic
mapped feature tuple for **identity only**, not grammatical-tag accuracy.
Ignore compound-only and positional multiword component records as
standalone evidence. Strictly leave participles and other unknown tags
unsupported rather than infer identity from stem similarity. The projection
does not claim complete semantic-sense disambiguation.

The returned native analyzer must be filtered by `accepted_surfaces`.
General rule fallback outside that set is not publisher evidence, and
`excluded_surfaces` gives explicit known abstentions. Raw citation forms,
lemgrams, source words, inventory, and lookup keys must stay private.
No source originals, dictionary rows, fitted weights or authentic labels
are committed here. Aggregate query dispositions alone are not a gold
accuracy score. Focused tests use exclusively invented XML.

Follow-up consumer: classification-engine #1529.

The optional FormRepresentation `inherent` property may occur more
than once. It is not read as identity evidence; ignore it explicitly while
retaining uniqueness checks for citation, lemgram, POS and WordForm msd.
