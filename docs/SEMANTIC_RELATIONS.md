# Semantic relation schema (D1)

Schema for D2 (lexicon ingestion) and D3 (selective expansion).
Implementation: `src/tokenizer_engine/semantic_relations.py`; authored
fixtures in `tests/test_semantic_relations.py`. Schema only — no
lexicon, no expansion, no accuracy claim.

## Kinds and direction

`synonym`, `broader`, `narrower`, `related`, `abbreviation`,
`antonym` — all directional assertions from source to target,
optionally scoped by `context` (domain/register) and `sense_id`.
The inverse of an assertion is a separate assertion: `bil broader
fordon` does not silently create `fordon narrower bil` for lookup;
`inverse()` constructs it explicitly for a consumer that decides to
use it.

## Guards

- **Related ≠ synonym.** Only `synonym` and `abbreviation` are
  expansion-eligible. `related`, `antonym`, `broader` and `narrower`
  never expand by default — the failure mode of unconditional
  expansion is unrepresentable through `expansion_targets`.
- **No transitive closure** in lookup: direct asserted edges only.
  Closure is a D3 policy decision with its own precision gate.
- **Context scope is enforced in lookup**: a finance-scoped synonym
  does not apply unscoped or in another domain. A source sense ID also
  requires an exact match. Contract export preserves both restrictions.
  Inverting a sense-specific edge requires the new source sense ID.
- All kinds map onto the contract's registered relation kinds
  (`to_relation_assertion`), including `abbreviation`/`antonym`,
  which the older `sense_lexicon` relation set lacks — D2 ingestion
  should adopt this schema rather than extend that set in parallel.
