# EXP018 amendment 05 — Unknown fallback must not destabilize top-k ties

**Correctness amendment, frozen before modifying code/tests, after earlier initial snapshot timings.** The new integer ranker is independent of historical EXP008's floating-point algorithm. A previously untested boundary case was found during post-review: a lexicon-recognized path can have **exactly the same quantized integer score** as the configured unknown fallback. If the unknown is only appended when the selected k leaves room, then sorting the fallback ahead of tied recognized paths can make k=1 and k=16 disagree on the first-ranked interpretation.

## New explicitly frozen ordering contract

Define a single canonical lexicographic total order:
1. higher exact **integer** score first;
2. at identical score, **recognized analyses before unknown fallback** (unknown is an abstention alternative, not a way to displace a surviving equally scored recognized path);
3. within equal recognized scores, fewer components first, then full stable lexical path key `(start,end,lexeme,linker,edit)` (not a truncated subset);
4. unknown is appended **only if** fewer than k recognized hypotheses survive the unknown-score floor, and follows all equally scored recognized candidates.

This must guarantee `rank_compiled(lattice,k) == rank_compiled(lattice,16)[:k]` for all 1..16 under the same compiled profile, including unknown-score equality and under dense ambiguity. The independent enumeration oracle must include the fallback in its expected result and avoid masking real tie discrepancies.

Concrete authored negative-control: `CompoundTokenizer({'aa':20}, unknown_score=math.log1p(20)+1.5)`, where whole-word and fallback quantize to the same score. Also test threshold ties for compound-only candidates and no-known-word cases, Unicode, duplicate-path ties, 313 prior fixtures and the 44-character path oracle. No historical score, fixture or benchmark receipt changes. Fix must be limited to the new versioned ranker; preserve all earlier performance outcomes and rerun full focused controls.
