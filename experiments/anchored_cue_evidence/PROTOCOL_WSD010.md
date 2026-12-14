# WSD010 — Per-occurrence reviewed contextual cues, with conservative semantic abstention

**Preregistered before implementation or prediction.** Base main at
`3d813620c10a06d92f3c8e87422bb653d5f7a949`, after merged BENCH046 and
EXP049. No public BENCH046 gold labels, private knowledge-bank text, pretrained
models, or third-party lexicons may be used for learning/tuning.

## Why this is needed

The public 56-case context challenge illustrates word-sense ambiguity, idioms,
polysemy and multiple occurrences of the same focus in one sentence. Existing
`SenseLexicon` has directly reviewed lexical relations and explicit templates
but **does not supply a contextual classifier**. Existing WSD001
`route_evidence` requires caller-supplied, declared evidence; it does not
extract local phrase evidence for each mention itself. A naive whole-document
bag of context cues can falsely attach an evidence family to both ambiguous
occurrences even when they are in different clauses.

## Independent experimental scope

Introduce a **task-neutral, standard-library** public opt-in:
`CompiledCueRules`, `CueRule`, `CueObservation`,
`compile_cue_rules`, `collect_cue_evidence(document, mention, rules)`,
and `route_cue_evidence(document, mention, candidates, rules, ...)`.
Compilation is caller-owned and sealed, preserving public rule/source
fingerprints, original Unicode coordinate bounds and declared family
provenance. **No built-in senses, synonyms, cue dictionaries, embeddings,
model-training data or global caches.**

The caller supplies reviewed rules identifying a specific original exact
surface, explicit candidate sense ID, cue tokens, directional side
(before/after), distance <=16 words, family/provider/strength, and token
matching mode (exact or explicitly approved suffix for compound
modifiers such as `köksgolvet`). The implementation must:
- use the existing `ContextDocument` word offsets and `require_mention`;
- locate cues separately for each annotated occurrence, never copying cues
  across same-surface focus occurrences or over hard `.,;!?` boundaries;
- match *contiguous* cue tokens without crossing punctuation and preserve
  exact codepoint + UTF-8 byte cue spans;
- never match a substring of another word unless an explicitly reviewed
  `suffix` rule requests it (no unapproved stemming, synonyms or
  general morphological guessing);
- collapse evidence using existing WSD001 source-family rules via
  `route_evidence`, preserving its conflict/abstention thresholds;
- support additional, caller-supplied independent evidence signals without
  claiming their statistical independence; reject unsupported rule
  candidate sense IDs rather than guessing;
- never invoke `render_approved` or change the source text; approved
  expansion remains a **separate gated consumer action**.

## Frozen authored comparison and controls

Freeze before implementation two independent source files:
`rules_050.json` with reviewed **fictional** cue declarations and
`cases_050.jsonl` with at least 24 heldout **authored, separately worded**
Swedish sentence/occurrence labels. This is a fixed **controlled capability
study**, not a statistically independent natural-language test. Different
surface wrappers and compound-modifier suffixes must not depend on
hardcoded sentence IDs or BENCH046 labels.

Three source-equivalent comparison arms, using the *same* reviewed cue
rules and unchanged WSD001 resolver thresholds
`min_score=2.0`, `min_margin=1.0`, `min_sources=2`:
A. **Abstain-all** (control; invalid as a general accuracy winner).
B. **Global cue matching** by the same rule inventory anywhere in the
   document; no occurrence locality. This is deliberately weak and only
   a leakage/control baseline, not a released public API.
C. **Anchored** local cues with hard clause/mention barriers.

Preserve each exact prediction and its reason, the original case/rule
SHA256, complete denominator, selected-case coverage and correctness,
abstention-control rate, and the number of cases with 2+ same-surface
occurrences. Report separate results for multi-occurrence and simple
sentences. No posthoc modifications to source labels, cue definitions,
selected thresholds or evaluation cases after first measurement to
claim an improved frozen score. Benchmark output and failure cases
must be archived even if candidate fails. Predeclared criterion:
**anchored** must be strictly better than global on same-surface
multi-occurrence cases while never selecting a sense for the
underspecified controls; otherwise retain as experimental/negative.
Exact source/evidence routing parity is mandatory for every rule match.

Adversarial tests: wrong Unicode/invalid span/boolean coordinates,
combining marks/NUL/emoji, same-surface focus twice with and without
punctuation, suffix-cue false positives, cross-clause bleed, phrase
contiguity, duplicate correlated-family rules, conflicting cues,
invalid rules, immutability/pickle, original source hashes, and
standalone public WSD001 regression suite. Do not claim one syntactic
heuristic solves arbitrary real Swedish contextual meaning or compound
head analysis.

## Environment and limits

Standard library Python 3.11 for deterministic functional experiment;
no expensive CI measurements are necessary for this non-performance
research. Focused exact-checkout unit tests under hash seeds 0 and 123.
Independently audit source/code/rule/case identities and original full
predictions. Preserve positive and negative outcomes, including
unspecified abstentions; do not silently relabel ambiguous gold.
No real Swedish publisher rights, generalization, calibrated safety,
metaphorical creativity, generative model bits-per-byte, production
vLLM throughput or peak RSS memory claim can follow.

## Administrative identifier correction

The authoritative original EXP050-labeled preregistration, committed before implementation and evaluated outcomes, remains at commit `e6d8c6484f5585e42943ee5dc19e4461c030d099`. This public WSD010 path is an identifier correction only; see [AMENDMENT_WSD010_01.md](AMENDMENT_WSD010_01.md). The case/rule fixtures, thresholds, protocol and original EXP050-labeled source receipts have not been retuned or rewritten.
