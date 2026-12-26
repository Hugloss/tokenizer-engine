# Representation contract v0

`tokenizer_engine.contract` (contract version `0.1.0`) is the shared
output representation for linguistic producers in this package and their
downstream consumers. It exists because each domain had re-implemented
spans, decisions and abstention with incompatible shapes and ad-hoc
reason strings. The contract is additive: existing module APIs
(`CompoundDecision`, `SenseDecision`, `SpellingLookup`, …) are unchanged,
and producers adapt into the contract.

## Types

- `SourceText` — immutable original text, SHA-256 identity, optional
  caller-declared `language` (never inferred).
- `Span` — half-open region with codepoint **and** UTF-8 byte offsets.
  Surface text is derived from the source, never stored.
- `Annotation` — one assertion about a span: namespaced `kind` from the
  registry (`compound.piece`, `identifier`, `negation.scope`, …),
  optional `label`, validated scalar `attributes`, `provenance`.
  No IDs in v0; identity is (span, kind, label) within a decision.
- `Hypothesis` — ranked candidate analysis. `partition=True` tiles its
  span exactly; `partition=False` is a layer whose annotations may
  overlap. A ranked safe or suggested hypothesis must match its
  alternative, including the scalar types of annotation attributes.
- `Decision` — the consumer unit: `status`
  (`accepted`/`abstained`/`partial`/`unknown`/`empty`), `safe` output,
  `suggested` analysis, ranked `alternatives`, registry `reason` code,
  `evidence`, `provenance`. Abstention is structural policy, not
  calibrated confidence.
- `Score` — labelled by kind (`log_weight`, `heuristic_strength`,
  `boundary_marginal`, `probability`). `probability` requires a
  calibration receipt reference. Scores of different kinds are never
  comparable.
- `Evidence` — carries an independence `family`: evidence sharing a
  derivation family is one vote, however many channels report it.
- `Provenance` — origin, source identity/hash, producer, and a
  `config_fingerprint` so payloads from different configurations are
  distinguishable from the payload alone. Segment annotations include
  both split thresholds in the fingerprint. Multi-word expressions
  fingerprint the ordered caller lexicon and mentions fingerprint the
  requested target surface.
- `Transformation` — normalization/rewrite step; derived text is a
  separate `SourceText`, never a replacement.
- `RelationAssertion` — directional semantic relation (synonym, related,
  broader, narrower, derivational, abbreviation, antonym), direct edges
  only. Optional context and source sense ID constrain the assertion.
  Closure and expansion policy belong to consumers.

Unknown kinds, reason codes and score kinds are preserved and flagged
via `is_registered` / `reason_is_registered`, never silently dropped, so
newer producers do not break older consumers. Adding registry entries is
a minor contract version; removing or redefining them is major.

v0 carries ranked hypotheses only. A full lattice is a reserved
minor-version extension; its edge vocabulary is fixed now (an edge is a
`compound.piece` annotation with `linker`/`edit` attributes).

## Serialization (A7)

`tokenizer_engine.contract_io` provides `ContractPayload`, `dumps`,
`loads` and `payload_sha256`:

- Canonical JSON envelope (`contract_version`, `producer`, `source`,
  `decisions`, `relations`, `transformations`): UTF-8, sorted keys, no
  insignificant whitespace, non-ASCII literal. The canonical text is the
  hashed form receipts cite.
- Round-trip identity: `dumps(loads(dumps(payload))) == dumps(payload)`.
  Collections are captured at construction so repeated serialization
  preserves the same decisions and evidence even for iterator inputs.
- Parsing validates every invariant (offsets against the source,
  partition tiling, status/reason consistency, score rules, span
  `surface` convenience field) and rejects violations with
  `ContractFormatError` naming the JSON path.
- Unknown fields are preserved verbatim at every object level within
  the same contract major version and re-emitted on serialization.
- Consumers pin the major they accept (`loads(text, accept_major=0)`);
  a different major is rejected loudly, never partially interpreted.
  The pin must be a nonnegative integer. The writer also checks the
  version format and producer metadata before emitting JSON.

## Compound conformance (A6)

`CompoundTokenizer.decide_contract(word, top_k=3, language=None)` returns
`(SourceText, Decision)` adapting `decide()` without changing its
semantics, ranking or scores:

```python
from tokenizer_engine.compounds import CompoundTokenizer

splitter = CompoundTokenizer({"skog": 20, "väg": 20})
source, decision = splitter.decide_contract("skogsväg", language="sv")
assert decision.status == "accepted"
assert [a.label for a in decision.suggested.annotations] == ["skog", "väg"]
assert decision.suggested.annotations[0].span.surface(source) == "skogs"
```

Mapping: whole-word/compound clash → `abstained` /
`whole_vs_part_clash` with the unsplit form as safe output; recognized →
`accepted`; unknown-span partial → `partial` / `unknown_constituent`;
no analysis → `unknown` / `no_candidate`; empty input → `empty`.
Compound scores are labelled `log_weight`, never probabilities.
A literal one-piece lexicon match emits `compound.whole`. An inflected
head can also cover the entire word. It emits `compound.piece` to keep
the edit alongside the lexeme and exact surface.
Provenance fingerprints cover flags, live penalties, the caller lexicon and `top_k`.

These are mechanism and conformance guarantees on authored fixtures.
They establish no Swedish accuracy claim; that waits on gold evaluation
(EXP063) and downstream ablation.
