# WSD010 — Explicit per-occurrence reviewed context cues

`tokenizer_engine.contextual_cues` is a standard-library, **opt-in evidence
adapter**. It does **not** contain a Swedish meaning dictionary, trained
sense classifier, automatic synonym translator or hidden global cache.
A caller supplies reviewed exact original cue surfaces, approved
direction, source family/provenance and an explicit set of candidate
sense IDs. WSD001's existing `route_evidence` still decides whether
there is enough independent, nonconflicting evidence to select a sense.

## Example: two meanings of “bilade” in one sentence

~~~python
from tokenizer_engine.contextual_cues import (
    CueRule, compile_cue_rules, collect_cue_evidence, route_cue_evidence,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument

rules = compile_cue_rules((
    CueRule("bilade", "drive", ("ner",), "after", 4,
            "motion", "reviewed_direction"),
    CueRule("bilade", "drive", ("till",), "after", 5,
            "destination", "reviewed_destination"),
    CueRule("bilade", "demolish", ("upp",), "after", 4,
            "demolition_particle", "reviewed_particle"),
    # Explicit, caller-reviewed *suffix*, not guessed morphology.
    CueRule("bilade", "demolish", ("golvet",), "after", 6,
            "construction_object", "reviewed_compound", match="suffix"),
))
candidates = (
    SenseCandidate("drive", "travel by car"),
    SenseCandidate("demolish", "break up a floor"),
)

document = ContextDocument.from_text(
    "Siri bilade ner till Malmö, men Oskar bilade upp badrumsgolvet."
)
first, second = document.mentions("bilade")
travel = route_cue_evidence(document, first, candidates, rules)
construction = route_cue_evidence(document, second, candidates, rules)

assert travel.chosen_sense == "drive"
assert construction.chosen_sense == "demolish"

# Public, inspectable exact original byte offsets and family evidence.
for observation in construction.observations:
    print(observation.rule.family, observation.cue_span,
          observation.byte_start, observation.byte_end)
~~~

The rule compiler is **caller-owned** and returns an immutable,
pickle-compatible `CompiledCueRules` with `rules`, `by_focus`,
`source_sha256` and `for_surface(surface)`. Different exact focus
forms require reviewed declarations; no stemming, implicit lemmatization,
translation, synonym transitivity or case-normalized source rewrite
occurs. Casefold is used for **lookup only**; original source characters,
Unicode codepoint offsets and UTF-8 bytes are never discarded.
A `CueObservation` exposes its source `CueRule`, full original
`cue_span`, `byte_start`, `byte_end`, `word_distance` and
the `EvidenceSignal` passed into the unchanged router.

Only **contiguous** reviewed cue tokens are matched. Each
`within_words` bound is at most 16. The extractor scans no more
than that bounded neighborhood of the annotated original word.
Hard punctuation (`.,;!?:`) or another identical ambiguous focus
stops source evidence from crossing into a different clause/occurrence.
This is a deterministic conservative heuristic, not a syntactic
dependency parser: punctuation-free clauses with unrelated subjects
can still contain misleading cues, and compounds may have
meaningful structure beyond the caller's permitted suffixes.

## Combine independently supplied evidence without automatic expansion

Call `route_cue_evidence(..., extra_signals=(...))` to append signals
from a separately identified source (such as an approved terminology
provider). Every signal retains its `sense_id`, `family`,
`provider`, `strength` and provenance detail. The original
`route_evidence` still collapses correlated providers within each
declared family and abstains if fewer than two independent families,
the score floor or winner-vs-runner-up margin is insufficient.
**Declaring different family names is not proof of actual statistical
independence.** Unknown sense IDs are rejected; empty evidence
remains an abstention.

A selected sense **does not authorize a synonym, metaphor
interpretation or surface substitution**. A separate caller must
explicitly supply source-cleared, reviewed `ExpansionTemplate`
objects to the unchanged `render_approved()`, which enforces
the original word form, following-word requirements, byte-exact
source identity and collision checks. There is deliberately no
automatic connection from cue matching to a generated replacement.

## Frozen controlled research and limitations

WSD010 (originally EXP050) preregistered 29 authored reviewed cue declarations and
44 separately worded, authored cases before the implementation.
The local anchored extractor answered **34/36** answerable controlled
cases, abstained on all **8/8** ambiguity cases, and correctly
distinguished **15/16** occurrences appearing with another same-form
focus in the same authored source. Whole-document cue matching (a
deliberately weak leakage control) answered only **20/36** clear
cases and **1/16** repeat-occurrence cases. All 44 complete original
predictions, source hashes and two originally failed digital-file
examples remain in the experimental archive. The selected-only
34/34 correctness rate is too small, authored and non-blind to
serve as a reliable real-language precision estimate.

Read the [frozen protocol](../experiments/anchored_cue_evidence/PROTOCOL_WSD010.md),
[full results](../experiments/anchored_cue_evidence/RESULTS_WSD010.md),
[original seed-0 receipt](../experiments/anchored_cue_evidence/receipt_WSD010_seed0.json),
[seed-123 receipt](../experiments/anchored_cue_evidence/receipt_WSD010_seed123.json)
and [independent source/score auditor](../experiments/anchored_cue_evidence/audit.py).
See [the administrative ID amendment](../experiments/anchored_cue_evidence/AMENDMENT_WSD010_01.md): the original pre-evaluation EXP050 commits and exact first-run JSON receipt bytes remain preserved without retuning. This identifier correction prevents a concurrent unrelated root-graph EXP050 collision.\n\n**Do not train/tune on the BENCH046 public challenge and then call
its own resulting score held-out accuracy.** Private knowledge-bank
text and answer keys are never required by this API. Natural Swedish
word-sense, semantic generalization, calibrated uncertainty, compound
boundary truth, generative model quality and production throughput
remain unqualified.
