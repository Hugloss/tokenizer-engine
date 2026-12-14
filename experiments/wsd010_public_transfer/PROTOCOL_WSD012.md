# WSD012 — Immutable WSD010 cue transfer to the earlier public BENCH046 challenge

**Frozen before running this independent comparison.** Baseline merged
main `0d3d5d1ca82889bdb7565187cb80e87f3dd347c0` with independently
source-pinned WSD010. This experiment evaluates a *previously public*
challenge without modifying the cue rules, code, threshold, challenge gold,
or original WSD010 receipts. No new model trained or semantic cues fit.

## Source and evaluation contract

Use the original BENCH046 first-party-authored public source
`benchmarks/context_challenges/cases.jsonl`, exact original Git blob
`b9c96cd03bb62bb39bfebcc0175d7f2f40ac361f`, and the already
preregistered WSD010 authored cue inventory
`experiments/anchored_cue_evidence/rules_050.json`, exact Git blob
`332f1a6a5b7baab97dc0df3d71d65db1d531dc88`.
**Never** modify either original source or tune based on BENCH046 outcomes.

BENCH046 has 56 original source-linked focus cases. Exactly 14
original focus surfaces match WSD010's original four supported forms
(`bilade`, `nyckeln`, `handduken`, `fil`). The **remaining 42
unsupported** cases must still receive an explicit `null` abstention
and remain in the full denominator, rather than being silently dropped.
The original BENCH046 per-case gold labels, rationales, group names and
phenomena are **scoring data only**. The predictor receives **only**
`text`, `focus`, `occurrence` and an opaque case ID, and the original
already fixed WSD010 rules; no use of gold/split/group labels to choose
an output. Exact unchanged original WSD001 min score 2, min margin 1,
min independent family count 2 and per source cap 3.

Compare two frozen control policies:
A. **Abstain-all** (exactly `null` on all 56).
B. **Original unchanged WSD010 anchored cue provider**. All unsupported
focus forms remain `null`. No global-cue baseline required, because
the original WSD010 controlled 44-case study already measured that
deliberately weak source-leakage control.

Report per-case original `id`, word and codepoint/UTF-8 offsets,
predicted sense or `null`, decision reason, supported/unsupported flag,
matched source cue families and whether the original gold label
was correct. Report full **56-case exact accuracy and required abstentions**,
14-supported-case exact accuracy and selected clear-case precision,
supported/unsupported answerable coverage and error/abstention counts.
Include the original BENCH046 contrast group exact metric, separate
abstention-control unsafe-choice count and all negative cases.
Every original source input/lexical rule SHA256 and original prediction
tuple SHA256 must be committed to a raw receipt and re-audited.

**No performance promotion gate** for this nonblind transfer check:
the goal is observation and revealing false positives/misses. A passing
original WSD010 authored 42/44 ratio is not transferred or advertised
as natural-language accuracy. An unchanged-rule transfer may
perform much worse; retain that result as-is without retuning.

## Bias and rights caveats

BENCH046 was public and visible during WSD010 development, and its
provisional first-party editorial labels have not undergone independent
linguist adjudication. This **is not a blinded, statistically independent
or rights-qualified external corpus**. Even if the WSD010 rule strings
are unchanged and original source SHA identities are pinned, the
researcher had potential benchmark exposure. Interpret this as an
*immutable prior-public stress check*, not a heldout test.

No private learning-knowledge-base content, question answer keys,
source discovery, WSD005 real-publisher ZIP, pretrained model, external
API or generated synonym text. Do not copy novel publisher material
into this repository. Independent source copyrights and actual
real-world semantic risk remain unresolved.

## Verification

Run the source-pinned evaluator at Python3.11 hash seeds 0 and123,
verify strict all-56 predictions and exact source spans, all original
positive and negative controls. Independent auditor should recompute
all raw metrics from the full predictions without calling the predictor
or relying on its headline score, reject single nonmedian prediction,
wrong rule/source hashes, incomplete/duplicate IDs, forgery,
gold-influenced prediction and abstain-all denominator loss.
Keep original `tests/test_contextual_cues.py` and
`tests/test_context_challenge_benchmark.py` passing.
No historical default implementation or source files changed.
