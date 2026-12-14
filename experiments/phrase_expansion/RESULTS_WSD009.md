# WSD009 — Whole-phrase rewriting qualification record

**Qualification: PASS for an opt-in engineering correctness API, not a trained language model.** The original WSD001 single-word renderer, default tokenizer and historical experiment receipts remain unchanged.

## Tested exact source and execution

- **Code-tested head:** `f795bd5f51a2abd58672634302aeacb39d0e40a2`
- **GitHub Actions run:** [#49398269163](https://github.com/Hugloss/tokenizer-engine/actions/runs/49398269163), conclusion **SUCCESS**.
- **Environment:** CPython 3.11 on Ubuntu runner, CPU affinity **0,1** (two pinned cores), independent `PYTHONHASHSEED=0` and `123`, no model downloads or training.
- **Per seed:** 12 new public phrase API tests, 2 experiment-local controls, 69 existing sense/lexical/byte-offset/compound/reliability/challenge regression tests and 54 research-ledger tests = **137/137 passed**.
- **Total:** **274/274 executed tests passed** across two independent hash seeds; no reported skips or failures. The source-derived research inventory was also computed without error.
- This is a deterministic functional verification with authored fixtures, **not** an estimate of held-out meaning accuracy. No timing/speedup claim was measured.

## Final combined-main qualification and retained unsuccessful preflight

- **Final verified PR head:** `158cddb559922212003075e505009830c418deab`.
- **Pinned upstream main:** `ee2e32b54e9e3ec54fe3a31e4f4cf6150b618838` (includes merged WSD008).
- **Runner-only, non-pushed merge SHA:** `236ec0b0b70e587d58b4e39002bed54b718e5d91`; no repository source file was modified during this merge.
- **[Integrated verification run #49399323126](https://github.com/Hugloss/tokenizer-engine/actions/runs/49399323126): SUCCESS**, Ubuntu CPython 3.11, **two pinned CPU cores (0,1)**, independent `PYTHONHASHSEED=0` and `123`.
- **Per seed: 163/163 tests passed:** 15 phrase expansion; 4 integrated WSD008/009 bridge; 9 WSD008 frames; 10 meaning-choice benchmark schema/scorer; 69 existing sense/lexical/source/challenge/compound/reliability regressions; 2 experiment-local; 54 research-ledger tests. **326/326 total**, no reported skips or failed assertions. The research inventory also validated twice.
- New Unicode guards reject CR/LF, Unicode NEL (U+0085), line (U+2028) and paragraph (U+2029) separators between phrase words/guards, while preserving exact nonbreaking horizontal whitespace. Reviewed source IDs and replacements with vertical control characters are rejected.
- The [unsuccessful preflight #49399288031](https://github.com/Hugloss/tokenizer-engine/actions/runs/49399288031) is preserved. Its 11 failed/error assertions were caused by **double-backslash fixture strings** that represented literal `\\u2028` or `\\n` text instead of real Unicode separator characters. The fixture spelling was corrected in the subsequently tested commit; the implementation's control policy was not relaxed to make tests pass. No results were discarded.
- Initial qualification run #49398269163 and its earlier 274/274 controls remain separate evidence; the final combined-main run adds WSD008 and Unicode safety coverage. **No runtime, WSD accuracy or production performance measurements were taken.**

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

The temporary CI workflow was removed after the final passing run. This cleanup and result documentation do not alter the code verified by #49399323126.
