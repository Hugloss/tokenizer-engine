# WSD018 administrative study-number correction — original WSD015 evidence preserved

**This is an identifier correction, not a second or retuned experiment.**

Two independent research branches were started on the same initial main
`ed8c88179b95186cfa74e7bd6b097f3282c98e80`:

- [PR #97](https://github.com/Hugloss/tokenizer-engine/pull/97) was
  independently preregistered as **WSD015 — guarded same-sense recall**,
  built and verified using original source-dependent DEV thresholds,
  and merged at `06aa598ef50a5102c43a515426083767730eb9cb`.
  Its independently measured real Swedish 999-case clean test gives
  569 baseline correct versus **565** guarded threshold correct;
  same-sense TP improves **109 to 167**, while false positives
  rise **39 to 101**. The production/default model was **not** changed.
- [PR #100](https://github.com/Hugloss/tokenizer-engine/pull/100)
  independently preregistered a **different fixed Boolean vote
  portfolio** as WSD015. It used the already redacted WSD014
  complete 500 DEV/1000 TEST Boolean decisions **without** changing
  any source model score, original train-only character IDF,
  threshold or gold label. This separate experiment now has the
  canonical unique identifier **WSD018**.

Historical originals for the **renamed WSD018 portfolio study**:

| Evidence | Immutable original identity |
| --- | --- |
| First original protocol committed before model implementation or results | `6cdbf5ed9f0ab3a3152929986f391f329574b8ae` — `experiments/swewic_binary_portfolio/PROTOCOL_WSD015.md` |
| First original source/model tests | `a48d6a5bf28da6c70e24e9085c34cf20216aa281` and `a0931d12b8e8cd1796e527e572fc1686c60eb93b` |
| Original measured source checkout | `551e83ea0dbb29b8991266d0350516fd7d7eef05` |
| Original successful WSD015-labeled portfolio result | [GitHub Actions #49475451395](https://github.com/Hugloss/tokenizer-engine/actions/runs/49475451395), Python3.11.18, both hash seeds 0/123 |
| Complete 500 DEV + 1000 TEST portfolio prediction SHA256, identical both seeds | `aa96430ad5cbaadb3986b605a4b25c57c3bbbfbdc2a9bcd49f65aa8cc21a14f8` |
| Original raw redacted publisher cases / numeric baselines | `experiments/swewic_char_context/receipt_WSD014_cases.json` and `receipt_WSD014.json` at the original 551e... checkout |
| Original complete source-packed receipts | Original Git commits `21e4c97b69f82c1d0ca87a87cbbb52d454b8299d` (seed0), `d9f27b2192f18eef55d35c1a7922387b1e272532` (seed123); original `original_WSD015_seed{0,123}.json.xz.b64` payload bytes remain unchanged |
| Original numeric metadata manifests | First committed `f943f62b30ca140de45a305f00826723a3c0a313` (seed0), `0085de0d2e9d3bd7306515522e3cb6c2571a1f1b` (seed123) as `receipt_WSD015_seed{0,123}.json` |

The original public compressed data and historical WSD015-labeled JSON
**must remain byte-identical**. They may be moved under unambiguous
original-evidence filenames without editing their contents. A new
canonical `PROTOCOL_WSD018.md`, `RESULTS_WSD018.md`,
`VERIFICATION_WSD018.json` and `receipt_WSD018_seed*.json`
will identify the study in the generated research inventory. The
original historical Git paths and source SHA checks remain
accessible at the pinned commits above.

Do **not** silently rewrite either study's original protocol as if
the other never existed. The WSD018 primary protocol reflects the
same predeclared candidate policies, DEV-only threshold/admission
gates, full case denominators and original WSD015 code results.
The original WSD015-label values inside the measured candidate
envelopes remain their **historical provenance**, not a new
retroactive experimental identity.

Both independent studies have **negative overall-accuracy findings**,
and neither experimental alternative was promoted. WSD018's
original clean 999 portfolio remains: B1 char-IDF 569 correct;
positive-union 567 (same TP 109→130, FP 39→62); fixed blend/
majority 555; unanimous selected 906 with 509 correct.
This renumbering introduces **no new trained model, independent
labels, revised trial, accuracy claim or new test comparison**.
