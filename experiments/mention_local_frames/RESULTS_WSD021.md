# WSD021 — Repeated focus words no longer leak reviewed meaning evidence

**Outcome: source-isolation engineering gate PASSED on 36 preregistered
first-party-authored counterfactuals, not a held-out Swedish WSD
accuracy improvement.** The default WSD008 contextual-frame
evidence matcher now refuses to borrow ordered anchors, positive
cues or blockers from a second occurrence of the **same**
focus surface within one punctuation-free source stretch.
No trained sense model, corpus download, synonym lexicon,
compound morpheme rule, auto-rewrite or WSD001 admission
threshold changed.

## Original protocol, exact source and historical measurement

The [WSD021 protocol](PROTOCOL_WSD021.md) was committed at
`1b4ccd5b7fcaab0043e1c3dbd15d0a7a4f50f572` **before** the
implementation patch or first baseline observation.
All 36 [first-party reviewed source cases](cases.jsonl) and
[seven frozen context-frame rules](frame_rules.json) were
also committed before measurement.
Original base merged main `3e153f18dc7193bc49eeedbe27b9e1766e478842`.

**Original unchanged WSD008 baseline:**
[GitHub Actions run #49480578458](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480578458),
**SUCCESS**, Python 3.11.18, both hash seeds 0 and123.
The workflow verified the original current WSD008 source
**byte-for-byte against baseline main** before evaluating any
source cases. The original implementation source SHA256:
`fe4b32b8fde80d41d06351d47e229615db8a44418f406ca23af747dbb78693f0`.
Full original 36-case outcome SHA256 (identical both seeds):
`8c96b8fff8f483348c52b12d491971467b6fe378d7ffae417c7f4fadab382ee3`.
Both original [seed-0](legacy_WSD021_seed0.json) and
[seed-123](legacy_WSD021_seed123.json) unfiltered receipts
retain original source SHA, UTF-8/Unicode mention spans,
matched frame IDs, matched sense IDs, conflict/abstention
reasons, all 36 reviewed labels and original failure cases.

The original WSD008 frame matcher can read past a second
casefold-identical original focus. Its `_window` copied
another occurrence's cue or blocker, while `_ordered` could
**skip over** a repeated focus when `max_gap>0`, even if
the target anchor token was itself valid. Passing all the
previous WSD008 9/9 tests did not detect these specific paths.

Original source frozen scorecard: **22/36** reviewed source
evidence matches correct; **14** differed from the
reviewed locality requirements. Specifically:
- **Nine** incorrect nonempty matches on cases where the
  focus had no local reviewed cue.
- **Four** conflicting-sense cases where the other
  occurrence's cue turned one valid meaning into a
  false conflict/abstention.
- **One** valid source match suppressed by a
  `block_after_any` word belonging to a later focus.

These counts describe purpose-built bug probes,
not a real-language prevalence or word-sense accuracy rate.

## Minimal new source boundary

Only `src/tokenizer_engine/contextual_frames.py` changed:

1. The source `_window` stops before adding another
   token whose `casefold()` matches the *current mention's*
   original surface. This applies symmetrically before and
   after the focus; a blocker cannot veto a previous focus.
2. The source `_ordered` searches its existing bounded
   allowed gaps, but rejects candidate word spans if **any
   intermediate source token**, not merely the anchor token,
   is a second occurrence of the same original focus.
3. Frame matching remains otherwise **exact-case** and
   still uses the merged WSD019
   `horizontal_word_gap` for line/punctuation boundaries.
   Different words, alternate anchor words and prior
   backtracking behavior remain eligible. The original
   source, UTF-8/codepoint spans, cue declaration hashes,
   WSD001 threshold/margin/family semantics, WSD009
   whole-phrase renderer, WSD010 reviewed cue provider,
   WSD011 direct-only synonym rules, and safe compound
   analysis were not rewritten.

A second focus such as `Bilade` is a barrier for the
first `bilade` even though an exact-case frame rule
for `bilade` is not automatically applied to the
capitalized occurrence. No hidden case normalization or
morphology inference was introduced.

## All original postchange results

[**Original postchange run #49480865254**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480865254)
**SUCCESS**, exact measured candidate source checkout
`f6e2f17e5d67f8b81b5f2ec27f2682267c17844c`,
Python 3.11.18, two independent hash seeds 0/123,
**102/102 focused tests per seed (204/204 total)**,
including WSD008/WSD019 source gaps, WSD010, WSD013,
phrase expansion and WSD011 semantic alignment. Candidate
WSD008 source SHA256:
`1c4e4aa7fbc3b8c8fb08c8a742a9659a8621a97e018e59757d7f830247142eae`.

| Frozen controlled source-provenance check | Original | Corrected |
| --- | ---: | ---: |
| Exact reviewed support matches | 22/36 | **36/36** |
| Correct previous outcomes preserved | 22/22 | **22/22** |
| Borrowed-source false nonempty matches | 9 | **0** |
| Unjustified meaning conflicts | 4 | **0** |
| Valid frame blocked by later focus | 1 | **0** |

The fully archived original/revised comparison SHA256
(identical both seeds):
`57a0b5b3a0a3f07a3a0703d95b96c091d0da6dce782e1a21223cfae793b77728`.
Both unfiltered [seed0](receipt_WSD021_seed0.json) and
[seed123](receipt_WSD021_seed123.json) receipts retain
every original prediction, revised matched source/frame
evidence, all errors, original reviewed expectations,
source file fingerprints and original source mention
Unicode/UTF-8 offsets.

Original case categories include contradictory
`bilade ner` / `bilade upp` contexts, before/after
`nyckeln` cues, figurative `kastade in handduken`
ordered patterns, repeated-focus crossings with
`max_gap=3`, blocker `inte` on a later
`handduken`, exact mixed-case focus barriers, legitimate
single occurrences, punctuation and newline controls.

## Scope, independent qualification and scientific decision

**Accept this specific WSD008 source-locality correction;
do not infer improved natural-language semantic accuracy.**
The author-specified correct frame signal is not a
publisher-adjudicated *sense ID* and is not evidence that
the reviewed rules are linguistically appropriate outside
their original source domain. A frame remains a
reviewed caller-supplied hypothesis, not a model.
A compound can be structurally segmented without its
intended meaning being known; a synonym or idiom still
requires independently reviewed lexical relations and
contextual abstention.

The [independent original source auditor](audit.py)
reconstructs both old WSD008 and revised frame matching
without importing the WSD008 frame algorithm or
the WSD021 benchmark and re-verifies exact original
source/UTF-8 mention positions, true source SHA,
all 36 original outcomes, 36 corrected outcomes,
original category denominators and forged records.
[Deliberate corruption rejection tests](test_audit.py)
demonstrate denial of altered case IDs, sense labels,
individual source evidence, source hash and total score.
The independent audit and final merged-main verification
are required to qualify the release.

This experiment has **no independent test-set linguistic
accuracy**, trained model improvements, source/lemma-disjoint
real Swedish WiC result, compound meaning correctness,
metaphor/idiom precision, synonym inflection validity,
causal-LM loss, performance or peak RSS.
It also does not promote WSD018 vote portfolios,
WSD015 recall thresholds, WSD017 synonym-equivalence
calibrations or other unsuccessful research.
No publisher/private dataset inputs were used.

The study must keep all prechange failures and
original receipts, including any failed verification,
and remove temporary GitHub Actions after success.


## Independent auditor and unrelated research-index blocker

The first [independent source/score qualification run
#49481458237](https://github.com/Hugloss/tokenizer-engine/actions/runs/49481458237)
**FAILED as a whole workflow**, but the two-seed
WSD021 focused source tests and independent complete
receipt auditor **PASSED** before that failure:
**114/114 focused test executions per seed (228/228
total)**, plus independent full 36-case original and
candidate matching reconstruction. The source-independent
auditor verifies original Git source identities,
frame-source SHA256s, original Unicode/UTF-8 offsets,
all source-local cue/anchor/blocker witnesses and
both original 36-case digests. Deliberate fabricated
cases, senses, coordinates, frame IDs and aggregate
score mutation tests passed.

The workflow then failed in the **unrelated preexisting
project-wide research navigator**: its strict
`scan_experiments` loader did not recognize the already
merged `experiments/char_ngram_reference/PROTOCOL_CHARREF001.md`
naming convention. The separately opened
[Quality PR #107](https://github.com/Hugloss/tokenizer-engine/pull/107)
addresses that registry issue. It does **not** require
altering WSD008, the WSD021 original evaluation,
the source/case/label inventory or the audited
uncorrected negative outcomes. The failed run
and separate passing steps remain recorded in
[VERIFICATION_WSD021.json](VERIFICATION_WSD021.json).

**The research navigator was not qualified by that first
run.** Once the independent registry update is merged,
a combined latest-main verification must recheck both
original-source receipts and the strict study catalog
before claiming a fully passing workflow.


## Final integrated source and strict research audit

The unrelated research-ledger family incompatibility was fixed by
[merged Quality PR #107](https://github.com/Hugloss/tokenizer-engine/pull/107),
without changing WSD021 source, reviewed case data,
original fitted algorithms or either 36-row outcome digest.
WSD021 was reconciled with merged independent CHARREF001/002,
CHAREVID001, EXP058/059 and the strict ledger source changes.

[**Final combined exact-checkout qualification #49482311911**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49482311911)
**SUCCEEDED** at tested Git head
`e9348b78daf11903cf9d74656d993f8dbdcff712`,
Python 3.11.18, both hash seeds **0/123**.
The original/revised exact-source focused tests and independent
source-audit corruption controls passed **114/114 per seed
(228/228 total)**. The separate independent original
matching interpreter rechecked all **36** original legacy
and all **36** new source-bound frame witnesses, confirming
the unchanged original **22/36** and corrected
**36/36**, with all **22 original correct** retained.
The strict [research navigator](../../tools/research_ledger.py)
recognized **80 reviewed experiment directories**, including
WSD021, with **zero unreviewed** in its registry.
Every original failure and source receipt was retained.

The temporary branch-only GitHub Actions workflow was
**deleted after successful verification**, so no recurring
CI minutes are consumed. This was focused standard-library
source and documentation verification, not a full optional
neural/PyTorch training benchmark, natural-text WSD
evaluation, private question test or language-model run.
[VERIFICATION_WSD021.json](VERIFICATION_WSD021.json)
pins the earlier unrelated failed catalog run and this
independent successful final qualification separately.
