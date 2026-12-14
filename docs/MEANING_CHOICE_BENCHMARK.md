# BENCH050 — Contextual meaning-choice and selective abstention

**Purpose.** Add a distinct, versioned *interpretation selection* task alongside
BENCH046's original focus-word sense labels and private text-integrity gate.
This task does **not** make a tokenizer into a language-understanding model;
callers supply candidate semantic interpretations for an independent predictor
or hybrid pipeline to select. All cases below are independently authored public
fixtures, not copied from any private educational bank.

## Fixed authored challenge cohort

`benchmarks/context_challenges/meaning_choice_cases.jsonl` has **65 cases**
in **27 contrast groups**. Categories: polysemy, context-specific synonyms,
idioms, figurative vs literal language, compound meanings, negation, irony,
coreference and attachment ambiguity. **Seven** cases are underdetermined
and have `gold_choice: null`; an abstention is correct for those cases.
The model must select exactly one interpretation ID `a`–`d`, or return `null`.
Every case contains the original exact source `text`, `focus`, zero-based
`occurrence`, a short ordered `options` menu, editorial-only `gold_choice`
and `rationale`, and the challenge `group`/`phenomenon`.

All gold labels are **provisional first-party judgments**, not professionally
adjudicated annotations. A choice means "best among these offered readings",
not that the text admits no other valid paraphrase. In particular, single-word
focus positions in idioms are *anchors*, not word-by-word substitution rules.
These probes are public and **not a clean held-out test** for models that have
trained on or repeatedly been tuned against the repo.

## Run locally

From the public `tokenizer-engine` checkout with `pip install -e .`:

```sh
python -m benchmarks.context_challenges.meaning_choice validate
python -m unittest discover -s tests -p test_meaning_choice_benchmark.py -v
# Producer receives only text/focus/occurrence/options, never gold or rationale:
python -m benchmarks.context_challenges.meaning_choice inputs > /tmp/meaning_inputs.jsonl
# Independent producer writes ONE {"id":"mc-0001","choice_id":"a"} or null per case:
python -m benchmarks.context_challenges.meaning_choice score --predictions /tmp/meaning_predictions.jsonl
```

**No predictor is implemented here**: generating gold labels as predictions is
only a scoring-contract test. `inputs` removes `gold_choice`, `rationale`,
`group` and `phenomenon` and uses opaque case IDs; never provide the authored
answer file itself as model input. The private/hidden corpus must not be used
to fit, tune prompts on, or select a public benchmark challenger.

## Metrics and negative controls

Every supplied prediction must cover the exact fixed cohort, with no extras,
duplicates, invalid option IDs, or silent discards. Report full-denominator
exact accuracy; answerable-case accuracy, coverage, selected accuracy;
abstention-control accuracy; **unsafe choices when the correct action is
abstain**; wrong choices on answerable cases; and whole-contrast-group exact
success. Public output also includes per-phenomenon accuracy. There is no
benchmark "pass" threshold established by engineering tests.

Frozen trivial controls (implementation sanity, **not learned-model results**):

| Control | Full accuracy | Clear-case coverage | Whole contrast groups |
| --- | ---: | ---: | ---: |
| Always abstain | 7/65 (10.77%) | 0% | 0/26 |
| Always choose `a` | 27/65 (41.54%) | 100% | 9/26 |
| Gold-label oracle (contract test only) | 65/65 (100%) | 100% | 26/26 |

The `always a` control makes seven unsafe choices on ambiguous cases. **The
benchmark currently has no measured semantic-predictor performance.** Preserve
negative results and compare any real predictor at identical input and output
contracts. Future expansion should use reviewer-adjudicated, publisher-cleared,
strictly held-out data before claiming real Swedish semantic generalization.

## Privacy: distinct trusted local mode

The existing private-bank adapter handles *unlabeled text integrity* only.
This new benchmark does not import it, inspect its unpublished questions, or
copy any of its identifiers or keys into this public repo.

An independently prepared, reviewed **private** choice cohort can be scored
through `--private --cases PATH --predictions PATH` on a trusted local machine.
The public `inputs` export refuses `--private`; never export private prompts
through this CLI. Private scores require at least **30** valid examples and
**by default output only** `{ "status":"scored", "checked":N }`, no
individual predictions, labels, group statistics or source excerpts. A human
can explicitly opt into two rounded aggregate figures by adding
`--local-metrics` in their *private, local terminal only*. Do **not** pipe
private metrics into public CI, websites, external LLM APIs or public PR
comments. Parsing and scoring failures in `--private` print one generic error
without tracebacks, paths, data, hashes or question texts.

The 30-row and coarse-metric gate reduce accidental information disclosure;
**they do not guarantee differential privacy** and should not be confused
with a cryptographic confidentiality boundary. A user must trust both the
local evaluator and any model process that sees unpublished input.
