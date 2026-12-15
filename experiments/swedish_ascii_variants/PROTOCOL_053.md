# EXP053 — Swedish missing-diacritic and ASCII digraph candidate evidence

Preregistered 2026-12-15 before code or measurement. Base main 123134c75c480c09aba71f80f98b155987e71251. EXP051 and EXP052 implementations, protocols and receipts are immutable. No preexisting experiment queries are scored as new gold.

## Hypothesis and design

If a user cannot enter Swedish letters, a separate weaker candidate channel can recover plausible lexical forms, including compound words when present in the caller's vocabulary. It must not equate different words, official names, or parts.

Build a new opt-in key builder composing **all unchanged EXP052 keys**. Only originally alphabetic lower-case Swedish-letter tokens of at least four characters qualify (NFC/casefold is owned by existing index). Use the existing EXP051 spelling-channel signature and its applied edits as a seed for two additional symmetric keys:
- ASCII digraph, priority 40: å → aa, ä → ae, ö → oe.
- ASCII diacritic loss, priority 50: å/ä → a, ö → o.

Output explicit channel and traced edits on both source and query, including original spelling transforms. ASCII forms are indexed too so a canonical Swedish form can be retrieved from an ASCII query. These are engineering hypotheses, not a normative transliteration standard or semantic equivalence. Preserve exact/normalized precedence; heuristic-only proposals never authorize a trusted form; do not strip other accents, modify the byte codec, infer aliases, or apply additional rules to mixed script, numeric, punctuation tokens. Whole-word retrieval requires a vocabulary entry, and does not prove component boundaries. Historical f-before-d and noninitial pronunciation are not added in this study.

## New authored diagnostic

Freeze a distinct caller vocabulary and fresh fixture before measurement: digraph substitutions; missing marks; compositions with w/qv/historical spelling; multiple diacritics and compound-name words; ambiguous collisions between Swedish lexical forms; exact forms and part identifiers; negative out-of-language, mixed-script, punctuation and unsupported controls. Compare unchanged EXP052 and new EXP053 on identical cases, plus unsafe first-match acceptance. Record hit@1/@3, exact lexical identity preservation, candidate-bearing negative/ambiguity cases and false accepted matches, complete row-level misses. Gold retrieval forms are not entity aliases and no fitting occurs. This is hand-authored, rule-co-designed, not independent gold. Prior five missed EXP051 cases were motivation, not part of this fixture or new scores. No tuning on this evaluation, run both seeds on two logical CPUs, record exact Git blob/SHA-256 identities, deterministic receipts, focused and prior tests. Do not claim real Swedish, classification or runtime gains.
