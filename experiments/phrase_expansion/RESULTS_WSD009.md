# WSD009 — Whole-phrase rewriting qualification record

**Qualification: PASS for an opt-in engineering correctness API, not a trained language model.** The original WSD001 single-word renderer, default tokenizer and historical experiment receipts remain unchanged.

## Tested exact source and execution

- **Code-tested head:** `f795bd5f51a2abd58672634302aeacb39d0e40a2`
- **GitHub Actions run:** [#49398269163](https://github.com/Hugloss/tokenizer-engine/actions/runs/49398269163), conclusion **SUCCESS**.
- **Environment:** CPython 3.11 on Ubuntu runner, CPU affinity **0,1** (two pinned cores), independent `PYTHONHASHSEED=0` and `123`, no model downloads or training.
- **Per seed:** 12 new public phrase API tests, 2 experiment-local controls, 69 existing sense/lexical/byte-offset/compound/reliability/challenge regression tests and 54 research-ledger tests = **137/137 passed**.
- **Total:** **274/274 executed tests passed** across two independent hash seeds; no reported skips or failures. The source-derived research inventory was also computed without error.
- This is a deterministic functional verification with authored fixtures, **not** an estimate of held-out meaning accuracy. No timing/speedup claim was measured.

## Observed controlled contrasts

| Authored control | Reference behavior | WSD009 behavior |
|---|---|---|
| `Hon kastade in handduken och avslutade projektet.` | Existing focus-only renderer produces `Hon kastade in gav upp ...` when supplied the idiom sense | Whole selected, reviewed phrase becomes `Hon gav upp och avslutade projektet.` |
| Literal `handduken i tvättkorgen` with deliberately mistaken idiom evidence | No reliable full-phrase semantic guarantee from head selection alone | Missing right guard blocks replacement |
| Metaphor `nyckeln till gåtan` | Whole metaphor cannot be replaced by only a focused noun | Complete reviewed phrase can be replaced; literal `nyckeln till dörren` and punctuation-separated contrast stay unchanged |
| Two `bilade` occurrences, demolition vs car journey | Head-only substitution leaves some directional phrase structure unchanged | Approved complete local phrases yield `mejslade upp` and `körde bil till` without crossing occurrence boundaries |
| Source replacement and conflicting edits | Existing source-hash safety remains required | Stale SHA, conflicting templates, repeated anchors and overlapping consumed spans fail closed |
| Unicode positions | Original bytes must remain reversible | Exact old/new UTF-8 byte and codepoint indexes verified, including `Åsa` and emoji |

The evidence used to select each sense is **authored/oracle-like and supplied separately**. WSD008 independently contributes exact reviewed context cues, but one frame family alone does not satisfy WSD001's two-family gate; a separate WSD009/WSD008 bridge now tests their composition. Same-line-only phrase guards are an additional safety restriction under integrated verification. It is not a tokenization model, parser or semantic predictor. The guards are explicit local word conditions; they do not prove an idiom is figurative in arbitrary text.

## Scientific decision and limitations

**Retain as opt-in.** Whole-phrase replacement is necessary for many idioms and metaphors, and the correctness tests show that the new API can express it without changing historical WSD or source bytes. Production activation would still require reviewer-approved lexical relations, trained or externally supplied context evidence and an independent selective-risk evaluation.

**Not established:** learned Swedish WSD accuracy, compound-boundary F1, synonym/metaphor precision on real corpora, right-to-publish language resources, token compression, causal generative LM loss, throughput or cross-domain generalization. A future study must freeze rights-cleared original text and gold phrase spans before evaluation, separate lexemes/source families across train/dev/test and report coverage alongside error rates. Negative literal and abstention controls must remain in the denominator.

The temporary CI workflow used for qualification is intended to be removed before merge. Removing only that workflow does not modify the tested source files.
