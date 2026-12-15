# WSD020 amendment 01 — source-exposure study administrative renumbering

**This is NOT a second experiment, model refit, new preregistration or
change to any original source-derived number.**

Two independent studies were developed concurrently from the same
source main `1331b0388c84556cd4da8952b5ca8bbf7a76258a`:

- [PR #104](https://github.com/Hugloss/tokenizer-engine/pull/104)
  became **WSD019**, the task-neutral horizontal source-gap safety
  correction, with documents
  `docs/WSD019_SOURCE_GAP_PROTOCOL.md` and
  `docs/WSD019_SOURCE_GAP_RESULTS.md`.
  It concerns preventing source cues crossing vertical whitespace.
- [PR #102](https://github.com/Hugloss/tokenizer-engine/pull/102)
  independently preregistered WSD019 as an exact normalized Swedish
  focus-form exposure audit. It was committed first at
  `f41cbe47e724040cf3f4d71a9cbe8dfcd8b0c4d6`, and its original
  publisher-source run used exact code checkout
  `4751ef7ac2458779da0144ba7bf0d3f11fb3bfee`
  ([successful #49478864550](https://github.com/Hugloss/tokenizer-engine/actions/runs/49478864550)).

To avoid implying that two unrelated studies share one mathematical
claim, **the canonical public label for the latter is WSD020**.

The original frozen
[PROTOCOL_WSD019.md](PROTOCOL_WSD019.md),
[RESULTS_WSD019.md](RESULTS_WSD019.md),
`evaluate.py` original `study="WSD019"`,
and the entire source-pinned
[receipt_WSD019.json](receipt_WSD019.json) remain **unchanged**.
The complete original receipt SHA256 is
`f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7`. No source word, annotation,
case flag, WSD014 Boolean prediction, 999-case clean denominator,
model decision, threshold or source hash was rewritten.

The new [canonical WSD020 protocol pointer](PROTOCOL_WSD020.md),
[canonical results](RESULTS_WSD020.md) and
[WSD020 administrative receipt](receipt_WSD020.json) link to that exact
original measurement. A separate [wrapper auditor](audit_wsd020.py)
checks the original source/receipt SHA and all WSD020 identity fields
without publisher data; its independent original numeric auditor
continues to audit the original WSD019 raw source record.

Do **not** quote the original WSD019 source-exposure run as results of
the source-gap correction; do not aggregate those outcomes or claim a
second independent sample from the administrative renumber.
