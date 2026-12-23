# Sense evidence audit (D5)

Honest evidence level of the sense work, audited 2026-12-23. This is
the D5 gate record; D6–D8 build on it, D9 evaluates independently.

## What exists

- `sense_router`: caller-supplied evidence signals routed per mention
  with abstention; no automatic lemmatization, synonym substitution or
  probabilistic rewrite. Expansion templates are caller-authored.
- `sense_fusion` / `sense_lexicon`: typed relation graph and
  abstaining fusion over caller-supplied lexicon data. No admitted
  Swedish sense lexicon is bundled or ingested (B5/B6 open).
- SweWiC 2.0 studies WSD001–WSD021 (see benchmark registry).

## What the real-data evidence actually shows

- The only real-Swedish sense result is **binary same/different usage**
  on SweWiC 2.0: best 569/999 (56.96%) train-IDF character-context
  cosine (WSD014), vs 542/999 word-IDF. Same-sense recall is weak
  (109/500); follow-ups (guarded recall WSD015, vote portfolio WSD018)
  were negative or mixed and are preserved as such.
- **No sense-ID prediction has been evaluated on real data.** Binary
  same/different is not per-occurrence sense assignment, and no sense
  inventory with gold labels is admitted yet.
- **No clean held-out test remains**: the SweWiC test set has been
  viewed repeatedly across WSD006–WSD018. Further tuning against it
  would be test-set fitting; new claims need a fresh source-disjoint
  cohort or a pre-registered protocol on untouched data.
- Router/fusion behaviour beyond SweWiC is authored-fixture and
  synthetic evidence only (SEM004 family).

## Consequences for D6–D9

- D6 (directional ranking) and D8 (abstention calibration) must
  pre-register against data not used for WSD014–WSD018 selection, or
  report as exploratory.
- D7 (multiple occurrences) needs per-occurrence gold; SweWiC pairs do
  not provide it.
- Any sense accuracy claim before then would overstate the evidence;
  the correct current claim is: binary usage similarity slightly
  above word-IDF baseline, sense assignment unevaluated.
