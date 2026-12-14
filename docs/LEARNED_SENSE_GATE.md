# Hybrid sense selection — reusable tokenizer-engine layers

This is an experimental **architecture**, not a trained Swedish tokenizer or a claim that synonym expansion improves generative AI. Keep morphology, lexical evidence, contextual meaning and surface rewriting separate. Reusing the same lexical sense across different contexts is desirable; blindly expanding every occurrence is not.

```text
                  EXACT ORIGINAL SENTENCE (UTF-8)
                              |
                    ContextDocument once
                    words + byte offsets
                              |
             ┌────────────────┼─────────────────┐
             |                |                 |
         Statistical       Linguistic        Contextual
        BPE/Unigram       lexicon/POS       learned encoder
        segmentations     compounds         dependency roles
             |                |                 |
             └────────────────┼─────────────────┘
                              |
                    externally supplied
                EvidenceSignal per mention
                              |
                  collapse correlated
                 sources by family name
                              |
                   learned family gate
                 + validation-only risk
                              |
                 choice or abstention
                              |
             ┌────────────────┴───────────────┐
             |                                |
     original remains intact         reviewed templates ONLY
             |                           if applicable
             └────────────────┬───────────────┘
                              |
                original + optional derived
                    annotated string
```

All external models and dictionaries are **optional providers**, not imported, downloaded or fitted when importing `tokenizer_engine`. The library exposes score families, alternatives, abstention and source fingerprint. No classifier, taxonomy or private dataset is part of the shared package.

## Example with externally supplied evidence

```python
from tokenizer_engine.learned_gate import FamilyModel, GatePolicy
from tokenizer_engine.selection_bridge import route_learned
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate, render_approved,
)

source = "Jag bilade upp golvet och bilade ner till Europa."
document = ContextDocument.from_text(source)
left, right = document.mentions("bilade")
senses = (SenseCandidate("travel", "körde bil"),
          SenseCandidate("demolition", "mejslade"))

# Toy weights for this example, NOT fitted Swedish model weights.
model = FamilyModel(("travel", "demolition"), ("syntax", "lexicon"),
                    (4., 3.), (0., 0.), "example-manual-weights", 0)
policy = GatePolicy(0.7)

def evidence(sense):
    return (
        EvidenceSignal(sense, "dependency", "syntax", 2.2),
        EvidenceSignal(sense, "lexical", "lexicon", 1.8),
    )

first = route_learned(document, left, senses, evidence("demolition"), model, policy)
second = route_learned(document, right, senses, evidence("travel"), model, policy)
assert first.heuristic.decision.chosen_sense == "demolition"
assert first.learned.choice == "demolition"
assert second.learned.choice == "travel"

# A sense decision is NOT authorization for a synonym substitution:
templates = (
    ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
    ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
)
out = render_approved(document, (first.routed, second.routed), templates)
assert out.original == source
assert out.derived == "Jag mejslade upp golvet och körde bil ner till Europa."
```

If `bilade` occurs with no compatible approved template, the output stays unchanged, even if a learned gate chooses a sense. If the context changes, re-run the analysis: old decisions are rejected by document fingerprint. All derived changes are separately inspectable in `out.records`.

## Correctness and cost discipline

- Calculate word spans and source byte offsets **once per document**, not separately for each model, occurrence or template. Expose `document.words` and `document.byte_offsets`.
- Use the strict `ContextDocument.mentions` index to get actual spans and provenance.
- Group semantically/architecturally related providers into the same declared family. Three different subword tokenizer names should not automatically triple-count evidence. The declared families are **not guaranteed statistically independent**.
- `FamilyModel` is a fixed-feature softmax selector trained on supplied labels. `tune_validation` chooses a threshold using validation only; the **15% observed-error target is not a statistical guarantee**, and the frozen WSD002 shift control violates it badly. Do not route high-stakes expansion from this experiment.
- `route_learned` exposes both the old heuristic and the learned selection. Consumers can inspect differences rather than silently replacing a baseline.
- The original `tokenizer_engine.compounds` DP and reversible UTF-8 codec retain their existing APIs. No loss of the original text to stemming, lowercase normalization or synonym substitution.
- `render_approved` uses literal reviewed forms with constrained following-word matches; it does not inflect arbitrary verbs. False cognates, negation, idioms and ambiguous phrase boundaries require richer linguistic evidence and new tests.

## Research required before real deployment

Acquire a rights-reviewed, independently annotated corpus with multiple occurrences of polysemous Swedish words (including both senses of `bilade`), compounds, proper names and synonymous phrases; use source/lemma/distribution-disjoint test splits. Benchmark: WSD exact sense accuracy, synonym/grammatical expansion precision, rejection/coverage curves, subtype failures, OOV compounds, byte round-trip, feature reuse/time and separately causal next-byte bits-per-byte for generative models. Preserve all negative outcomes and source identities.

See [WSD002 protocol](../experiments/learned_sense_gate/PROTOCOL_WSD002.md), [complete results](../experiments/learned_sense_gate/RESULTS_WSD002.md), and [safe renderer](CONTEXTUAL_SENSE_ROUTER.md).
