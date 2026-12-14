# WSD011 — Audited, context-bound lexical equivalence

The public tokenizer engine has separate primitives for:
- **Original word structure**: reversible compound segments (not meaning).
- **Contextual evidence**: explicit WSD001/WSD008 and independently supplied
  reviewed rules or trained source signals (not guaranteed truth).
- **Direct lexical relations**: WSD003 SenseLexicon with exact attested forms
  and provenance (not an automatic Swedish synonym database).
- **Optional phrase rewriting**: WSD009 exact source-bound whole-phrase
  rendering, only after an independently selected sense.

WSD011 introduces a *read-only* comparison consumer that answers a more
precise question: **Are the two already-selected meanings explicitly the same
sense or direct reviewed synonyms?** It does not conflate morphological
similarity, lexical association or surface identity with semantic equivalence.

## API

~~~python
from tokenizer_engine.semantic_alignment import compare_selected_senses
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence,
)
from experiments.sense_lexicon.fixture import build_toy

def reviewed_selected(text, focus, sense):
    doc = ContextDocument.from_text(text)
    mention, = doc.mentions(focus)
    candidates = (SenseCandidate(sense, "reviewed sample meaning"),
                  SenseCandidate("other_candidate", "other"))
    signals = (
        EvidenceSignal(sense, "reviewer", "syntax_review", 2.2),
        EvidenceSignal(sense, "secondary", "lexicon_review", 1.0),
    )
    return doc, route_evidence(doc, mention, candidates, signals)

left = reviewed_selected(
    "Jag använder en mus vid datorn.", "mus", "mus.device"
)
right = reviewed_selected(
    "Jag köpte en datormus.", "datormus", "datormus.device"
)
result = compare_selected_senses(build_toy(), *left, *right)
assert result.verdict == "equivalent"
assert result.reason == "direct_reviewed_synonym"
assert result.direction == "left_to_right"
assert result.left_source_sha256 == left[0].sha256
~~~

**Important:** this fixture supplies the decisions. It does NOT prove that
the library automatically inferred which sense the sentence expresses.
Production consumers must separately qualify their WSD models, reviewed
source independence and meaning lexicon.

## Exhaustive result interpretations

| Verdict | Exact condition | Safe implication |
| --- | --- | --- |
| equivalent | Same attested sense ID, or a *direct* reviewed synonym edge (either direction) | Candidate synonym equivalence for the reviewed senses, **not automatically grammatical substitution** |
| different | Two separately attested sense IDs of the same reviewed lemma | Explicitly different sense identities, even if the spelling matches |
| related_not_equivalent | Direct broader/narrower/related/derivational edge, with no synonym edge | Association is not a synonym: do not automatically substitute |
| abstain | Missing context decision, unattested sense/form, relation conflict, or no direct reviewed relationship | There is insufficient safe evidence to assert equivalence or difference |

Direct edges retain type, provenance and direction. There is **no**
transitive closure. An authored A→B and B→C synonym chain does not establish
A→C. If one pair has both a synonym edge and a contradictory non-synonym
relation, WSD011 abstains rather than silently accepting.

The result is a frozen immutable dataclass containing source SHA-256 for
both original contexts, exact source mentions, selected sense IDs, the
lexicon SHA-256 and any relevant direct edges. Stale document hashes and
forged original spans are hard errors. No text is changed, normalized,
lowercased, stemmed or re-encoded.

## Explicit non-solutions

- WSD011 does **not** learn sense disambiguation, idiom detection, compound
  compositionality, contextual embeddings or natural-language inference.
- A linked broad class (such as mus→gnagare in the synthetic WSD003 fixture)
  is **not** an interchangeable word sense; a related academic doctor and
  researcher are **not** synonyms by default.
- Source/target form and POS validity in the WSD003 lexicon do not alone
  establish inflection-correct replacements. Use the reviewed WSD001/WSD009
  renderer to generate a separate, optional text.
- An empty relation does not prove unrelated meanings; WSD011 abstains.
- The toy fixture is first-party authored testing only. Real SALDO,
  Swesaurus, SweFN and WordNet-SALDO imports need rights review,
  source-version reconciliation, POS and sense-ID mapping and independent
  linguistic annotation.

## Evidence and future accuracy experiments

The [frozen protocol](../experiments/semantic_alignment/PROTOCOL_WSD011.md)
and [authored tests](../tests/test_semantic_alignment.py) check safety
boundaries on toy lexical material; they are not real heldout performance.
SEM001's 36 focused public meaning choices and BENCH050's broader 65 cases
can both provide public stress tests for a future model, but must not be
treated as independently heldout if their visible labels inform training.

The real Swedish SweWiC WSD006 538/999 and 542/999 scores measure
binary same/different usage between contexts, not validated per-occurrence
synonym substitution. Do not compare these numbers as if they were the same
accuracy task or claim WSD011 raises them without a new isolated experiment.
