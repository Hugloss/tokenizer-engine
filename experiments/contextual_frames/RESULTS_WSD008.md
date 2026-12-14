# WSD008 — Original authored correctness results

**Source:** first-party, newly authored test inputs and declarative reviewed frames.
**Status:** focused behavioral checks pass; no real-language generalization
or publisher corpus accuracy is measured.

## Original verification

- PR: https://github.com/Hugloss/tokenizer-engine/pull/74
- Original clean workflow source commit: `08b128f462907ea3f7e18ebc1bf2c16ce3774890`.
- One-shot workflow: https://github.com/Hugloss/tokenizer-engine/actions/runs/49398050350
- Runner: Ubuntu, Python 3.11, standard-library package install.
- Invocation: `python -m pip install . && python -m unittest tests.test_contextual_frames tests.test_sense_router tests.test_sense_lexicon tests.test_compounds -v`.
- Result: **48/48 tests PASS** (9 new WSD008 tests, 39 compatibility tests).
- No downloaded corpora, optional Torch install, model training, heavy Actions job,
  causal language-model evaluation, or speed benchmark was involved.

## Verified capabilities

| Authored control | Observed behavior |
| --- | --- |
| Two `bilade` instances in the same sentence | Context-specific drive/demolish frame matches; distinct exact mentions |
| Gapped `kastade han in handduken` + reviewed project cue | Figurative frame matches |
| `kastade han in handduken i tvättkorgen` | Physical-towel frame matches, not figurative |
| Negated, punctuation-separated, unrelated literal usage | No unsafe figurative match |
| Same focus matching two conflicting sense frames | No signal; conflict retained |
| Multiple same-family frame declarations | Exactly one strongest signal |
| `skog+s+väg` plus reviewed lexemes | Accepted as structurally eligible if safely recognized |
| Known whole-form/compound ambiguity | No compound semantic signal |
| Contextual `mus` + reviewed WSD003 direct synonym | Approved derived `datormus` only with selected device sense |
| `mus` with unrelated cage context | Abstain and preserve original source |
| Unicode offsets / forged spans / malformed frames | Exact original evidence preserved or error raised |

WSD001's normal two-source-family threshold remains unchanged. The one-source
selection used in a demonstrative test is an explicitly weaker opt-in policy,
not a new default or validated accuracy threshold.

## Limitations and negative evidence

The tool produces **reviewed features**, not new inferred lexical knowledge.
It does not learn figurative senses, morphological semantics or synonyms from
unseen Swedish language. The tests explicitly show abstention on unknown or
ambiguous cases; this is intentional behavior, not a held-out false-negative
rate estimate. No new real-data score should be inferred.

In prior independent WSD006 real-data experiments, the nine-feature logistic
achieved 538/999 and the IDF-cosine baseline 542/999. WSD007 direct same-case
difference was only four cases and not statistically persuasive. WSD008 has
not evaluated those frozen cases and therefore does not change those results.

## Next experimental gate

Acquire and audit appropriately licensed public Swedish lexical and frame
resources, then create expression/source-disjoint train/dev/test material
covering compound sense relations, figurative contrasts, sense-specific
synonyms and abstention controls. Predeclare failure budgets, denominators,
macro-by-phenomenon metrics and independent paired comparisons **before**
observing any new held-out labels. Never use private learning-knowledge-base
rows in public evidence or CI.

The temporary verification workflow is to be deleted before merge so no
recurring GitHub Actions minutes are consumed.
