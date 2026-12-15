# WSD013 — Exact original cue-source boundaries and overlap audit

**Result: predeclared synthetic source-evidence safety gate PASSED.**
No natural Swedish sense prediction model, lexicon, synonym renderer,
language-model weights or production inference path was trained or changed.
The original WSD010 matched-evidence producer now conservatively stops
at every non-horizontal-whitespace source gap; source-span overlap
auditing is a separate **opt-in** API.

## Frozen original source, preimplementation comparison and verification

[Original pre-code protocol](PROTOCOL_WSD013.md) and 38-case
[first-party-authored exact source fixture](cases_013.jsonl) plus
[four reviewed cue-rule sets](rules_013.json) were committed before any
candidate change. The original source baseline was run on Python 3.11.18,
two independent hash-seed jobs, using unchanged WSD010 code whose
SHA256 was independently confirmed against original merged main
`6de23b8fabd26e67fe492b4a4475929cbdd4b61c`.

- **Original preimplementation baseline head:**
  `1eb807d438cda9063fecdd5b3f00cbed828f630c`.
- **[Original baseline run #49469861004](https://github.com/Hugloss/tokenizer-engine/actions/runs/49469861004): SUCCESS**, seeds 0/123, 15/15 existing WSD010 tests per seed; full original WSD010 implementation identical to main.
- **Original baseline source SHA256:** `c62f37c312661d49a845729ccfa2947604d2482f7b183f31b34c21985a483fb6`.
- **Both baseline complete-prediction SHA256:** `5a4044e89c5236ae8224890d3a4daa7405e74c20fea3b8407ad11e5ed8d3a04a`.
- [Original seed-0 legacy receipt](legacy_013_seed0.json) and [seed-123 legacy receipt](legacy_013_seed123.json): **all 38 original predictions, reasons, source spans and source fingerprints**.
- A preliminary baseline workflow [#49469721627](https://github.com/Hugloss/tokenizer-engine/actions/runs/49469721627) failed **before measurement**, because Python `str.splitlines()` treated U+0085, U+2028 and U+2029 embedded in the valid JSON strings as **record separators**. The baseline reader was corrected to split on JSONL's actual `\n` delimiter **without changing any frozen case, rule, label, WSD010 source or evidence policy**. The unsuccessful preflight is retained.

Original source-pinned, unchanged tests showed the legacy extractor would
consider line separators, NEL, U+2028/U+2029, slash, quotes and hyphens
ordinary traversable word gaps. In the 38 preregistered safety
controls it produced **17 false selections from source boundaries**
and four additional falsely confident duplicate/overlap cue outcomes.
These are constructed evidence-leak counterexamples, **not an
estimated real-world false-positive rate**.

## Qualified postchange results

[**Original postchange run #49470244785**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49470244785):
**SUCCESS** on exact candidate source head
`b257103884d10f77b697d5ed8942016238b1cf5c`,
Python 3.11.18, independent hash seeds 0 and123.
Both jobs passed **95/95 focused test executions each
(190/190 total)**, including new safety controls and
historical WSD008/WSD010/WSD012/WSD001 parity checks.

All original 38-case predictions and every accepted, suppressed and
conflicting original Unicode/UTF-8 cue span are archived in the full
[seed-0 candidate receipt](receipt_WSD013_seed0.json) and
[seed-123 candidate receipt](receipt_WSD013_seed123.json).
Both original postchange outcome SHA256s are identical:
`18733f277204a8b48376effdf44d8360b0af115e4b9f57ef549de688d2397442`.

| Frozen safety control | Original WSD010 | Corrected WSD010 | Opt-in source-disjoint WSD013 |
| --- | ---: | ---: | ---: |
| 12 same-line positives preserved | 12/12 | **12/12** | **12/12** |
| Correct vs boundary policy on all 38 | 21/38 | **38/38** | Not a separate policy comparator |
| Correct vs strict nonoverlap policy on all 38 | 17/38 | Not applicable | **38/38** |
| Unsafe selections across 10 vertical controls | 10 | **0** | **0** |
| Unsafe selections across 8 punctuation/other gaps | 7 | **0** | **0** |
| False selections from 3 alias, 2 nested, 3 conflict controls | 4 | 4 (historical default unchanged here) | **0** |
| Original WSD010 authored 44-case prediction digest | Frozen SHA | **Unchanged** | API does not replace default |
| Original WSD012 BENCH046 56-case prediction digest | Frozen SHA | **Unchanged** | API does not replace default |

The default **boundary fix** uses `_same_line_gap` to allow only
horizontal Unicode whitespace, including tab/NBSP, between an annotated
focus and source cues. It blocks punctuation, slash, quote,
hyphen/em dash, CR/LF, vertical controls, NEL U+0085, Unicode line
and paragraph separators. No original text or byte offsets are rewritten.

The opt-in `audit_cue_span_overlap` groups overlapping, source-anchored
cue observations into connected components. Multiple family aliases of
one original word or overlapping phrases contribute **at most one**
support. If a component asserts competing senses, **all** its
claims are suppressed, rather than choosing a favored sense
arbitrarily. The public immutable `CueSpanAudit` exposes
`observations`, `accepted`, `suppressed`, `conflicting`,
original SHA256 and original mention. A distinct method
`route_nonoverlapping_cue_evidence` passes accepted claims through the
**unchanged WSD001** multi-family score and margin selector.
No external unanchored signals are admitted by this opt-in strict
method. Explicitly preserving `route_cue_evidence` for historical
nonoverlap modes lets consumers choose their original APIs.

### Original error accounting

- Ten vertical/paragraph cases previously crossed a source
  break and selected a sense; all now abstain.
- Seven punctuation, slash/quotes/dashes or NUL cases previously
  selected through an unreviewed word gap; all now abstain.
- Two duplicated `ner` alias-family cases previously counted
  one observed word as two independent families; strict now abstains.
- One nested `ner` plus `ner till` case previously treated an
  overlapping phrase as two independent supports; strict now abstains.
- One competing `ner` sense case previously selected using the
  disputed word; strict drops all conflicting claims and abstains.
- All **12/12** positive examples, including multiword phrase
  boundaries, repeated focus occurrences, same-line tab/NBSP
  and reviewed floor suffixes, retained their original selection.

The stricter default boundary policy intentionally **removes**
some previously possible cue matches; unseen documents with
punctuation-adjacent cues may now abstain more often. This is a
**safety and explicit source evidence change**, not guaranteed
higher semantic recall. The immutable exact source receipts
prove only these frozen authored counterfactuals.

## Scientific decision and limitations

**Accept the source-boundary fix as a conservative WSD010 correction,
and expose source-disjoint support as an opt-in audited adapter.**
The original WSD001 two-family selector, WSD008 contextual frames,
WSD009 phrase templates, WSD011 direct synonym alignment and earlier
WSD010/WSD012 original 44/56 predictions remain source-identical.
Source-overlap is a necessary but not sufficient condition for real
**independent linguistic evidence**: two disjoint words can describe
the same construction, source or semantic signal; provider names are
caller declarations, not statistical independence certificates.

No hidden automatic synonym/phrase replacement, source access,
publisher corpus, pretrained model, trusted training labels, external
API, real Swedish sense accuracy, compound meaning, causal bits-per-byte,
peak process RSS or vLLM throughput was measured. Refer to the
[independent original Git-source, full-sample auditor](audit.py),
[deliberate corruption rejection tests](test_audit.py), and
[public API](../../docs/SOURCE_CUE_SAFETY.md) for precise
engineering and evidence limitations.
