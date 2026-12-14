# EXP050 — Whole-phrase rewriting qualification record

**State: implementation and public authored controls prepared; execution evidence pending.** Do not treat this report as a passed benchmark until it records a successful exact-source test run.

The opt-in \`tokenizer_engine.phrase_expansion\` module takes externally chosen sense decisions and reviewed exact-surface phrase declarations. The reference \`render_approved\` method remains unchanged; its single-focus substitution cannot replace a complete idiom, and this is why a separate API was introduced.

## Expected observable contrast (not independently tested yet)

The authored illustrative sentence \`Hon kastade in handduken och avslutade projektet.\` should produce:
- Existing head-only substitution: \`Hon kastade in gav upp och avslutade projektet.\` (grammatical failure).
- New whole-phrase substitution with explicit selected sense and approved right guard: \`Hon gav upp och avslutade projektet.\` (reviewed, contextual full-phrase output).

Literal-use guard failures, ambiguous/abstained meaning, source changes, punctuation and overlapping edits are independent negative controls. Original UTF-8 text is never changed in place; resulting Unicode/byte positions remain inspectable. The exact test count and passed/failed status will be entered only from an observed execution.

**No measured semantic model accuracy.** The fixture's declared evidence is selected by the test and cannot demonstrate learned metaphor understanding, new real Swedish compound boundaries, synonym reliability, token compression or causal LLM improvement. A separately held-out and rights-qualified evaluation is still required.
