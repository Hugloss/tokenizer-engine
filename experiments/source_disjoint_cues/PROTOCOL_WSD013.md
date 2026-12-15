# WSD013 — Same-line source boundaries and disjoint-cue provenance

**Frozen before candidate code or benchmark measurement.** Source base
`Hugloss/tokenizer-engine` main
`6de23b8fabd26e67fe492b4a4475929cbdd4b61c`, following verified
WSD010 controlled 44-case evidence and WSD012 frozen BENCH046 56-case
transfer. This is an accuracy/safety **engineering study**, not a trained
Swedish WSD model and not a new rights-qualified publisher corpus.

## Original source-level risks and hypotheses

1. Original WSD010 `_window` only stops at `.,;!?:` or the next
   same-surface focus. It does NOT stop at `/ - — ( ) " ' \r \n \v \f
   U+0085 U+2028 U+2029`. Thus two evidence families from **different
   clauses/lines** could select a meaning that should abstain.
2. Original WSD001 faithfully counts **caller-declared** evidence families.
   Two WSD010 rules with *different names for the same underlying source
   token* (or a shorter and longer overlapping cue) can falsely satisfy
   the two-source-family rule. Caller-named independence is not proof of
   independent source evidence, especially when WSD008 frames may
   share the same source words.

## Source and public contract

First freeze `cases_013.jsonl`, `rules_013.json` and the
source-identified pre-change **legacy** predictions, without changing
any original WSD010 code, original cue rules or 44/56 receipts.
The new source-neutral opt-in API:
`audit_cue_span_overlap(document, mention, rules)` returns immutable,
inspectable `CueSpanAudit` containing source hash, cue rule SHA,
original exact mention, *all* source-anchored cue observations,
accepted vs suppressed, and conflicting source-overlap observations.
`route_nonoverlapping_cue_evidence(document, mention, candidates, rules)`
calls unchanged WSD001's conservative evidence selection using **only
accepted original cue evidence**. It does not accept unaudited
`extra_signals`, assert statistical independence, train rules,
relax minimum score/margin, infer synonyms or change original source.
Repeated source tokens declared under multiple family names count as
**at most one source observation** in this strict opt-in API.

Overlap policy:
- Connected components of **overlapping nonempty original Unicode
  cue spans**, regardless of caller family names. Adjacent spans
  `[a,b)` and `[b,c)` are disjoint.
- A component containing cues for **competing sense IDs** is suppressed
  *entirely*, not arbitrarily assigned to the strongest declared cue.
- A single-sense component accepts **one highest-strength** source
  observation; ties prefer the more specific, longer cue (then
  lexicographic stable rule fields). All others are publicly retained
  as suppressed; nothing silently disappears from audit.
- This is a conservative necessary test for nonoverlapping source
  support, **not sufficient proof** of linguistic or statistical
  independence. Two disjoint words can still be semantically correlated.

Safe boundary correction in original WSD010 `_window`: only permit
**same-line horizontal whitespace** between the focus and successive
cue tokens. Any nonwhitespace punctuation/quote/slash/hyphen, CR/LF,
vertical tab/form feed, NEL U+0085, Unicode line U+2028 or paragraph
U+2029 separator stops source matching. This is a stricter
safety/correctness fix; previously reviewed same-line space/tab/NBSP
evidence remains eligible. No lexical normalization or changes
to WSD008 frames, WSD009 phrase templates, WSD011 direct synonyms
or default WSD001 scoring.

## Frozen controlled contrasts and criteria

Use only 38 newly authored, strictly source-pinned diagnostic
`cases_013.jsonl`, four source-identified reviewed cue groups in
`rules_013.json` (base / same-source aliases / overlapping
nested phrase / competing-sense overlap). All are first-party
authored and **not public BENCH046/BENCH050/SEM001 test originals
or private learning-knowledge-base questions**. Keep the same
source, candidate senses, original word-occurrence positions and
original WSD001 `min_score=2`, `min_margin=1`,
`min_sources=2`, `per_source_cap=3`.

Compare three original/evaluated arms:
A. **Frozen legacy WSD010** behavior on these exact fixtures,
   measured on source commit *before* implementing the fix.
B. **Boundary-corrected standard WSD010** `route_cue_evidence`,
   to qualify the default safety-only change.
C. **Strict source-disjoint WSD013 opt-in** routing on the same
   bounded cue inventory, to prevent duplicate source observations
   from inventing independent family support.

No external training or prompt tuning. Report all exact 38
predictions, matched cue spans, suppressed evidence and WSD001
reasons, per-phenomenon/category correct and unsafe selections,
correct positive same-line cases, all blocked vertical/punctuation
cases, overlapping aliased sources and conflict controls. **Primary
safety gate:** no unsafe selection on any frozen blocked source
or overlap-negative case; no previously correct same-line positive
case may regress; both original WSD010 44-case fixture outputs
and original WSD012 56-case transfer output digest must stay
**identical** to their preserved source-checkout outcomes.
No post-first-run label/rule rewording or cohort dropping to claim
a passing safety gate. If any gate fails, preserve all original
full-denominator results and refuse default promotion.

Functional tests must cover all documented vertical Unicode
separators, horizontal NBSP/tab, punctuation/hyphen/quotes,
original UTF-8 byte/codepoint source evidence, repeated same-form
focus, overlap graph transitivity, conflicting-sense overlap,
tie-breaking, caller forgery/staleness, immutability/pickle,
correlated families, external WSD008 signals not independently
validated, exact WSD001 selection and historical WSD012 parity.

## Qualification limits

Python 3.11, two independent hash seeds (0 and123), short
standard-library focused GitHub workflow, temporary CI file
removed afterward. Preserve original 38 legacy predictions
and both new outputs with independent Git source SHA, complete
case+rule digests and raw per-case observations in audits.
No performance/speed claim, real Swedish sense model accuracy,
natural compound-gold, idiom recall, independently validated
semantic independence, calibrated probabilities, vLLM throughput
or real publisher data rights follow.
