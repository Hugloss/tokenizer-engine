# Sense-specific lexical graph and reviewed surface expansion (WSD003)

This API composes with the separately versioned word-sense scorer, evidence-family gate and WSD001 grammatical template renderer. It does **not** solve semantic disambiguation by dictionary lookup, does **not** include third-party Swedish lexical data, and does **not** rewrite raw tokenizer input. The public core stays dependency-free.

```text
              ORIGINAL SENTENCE (kept byte-exact)
                             |
                   ContextDocument once
                             |
          ┌──────────────────┼─────────────────┐
          |                  |                 |
   Statistical/BPE       Morphology          Syntax /
   + Unigram signals     + compound          contextual
          |                  |                 |
          └──────────────────┼─────────────────┘
                             |
                      Evidence gate
                      choose/abstain
                             |
                 stable lexical sense ID
                             |
               ┌─────────────┴───────────────┐
               |                             |
        SenseLexicon lookup             typed relations
        exact original form              / synonym-only
               |                             |
               └─────────────┬───────────────┘
                             |
                   ReviewedExpansion
                   exact form + guards
                             |
                   WSD001 render_approved
                             |
                  original + optional copy
```

## Task-neutral public interface

`SenseLexicon(senses, forms, relations, expansions)` consumes independently supplied declarations and freezes them after validation. It exposes:

- `lookup(surface, pos=None)` → **all** exact matching senses (never one guessed winner).
- `relations(sense_id, kind=None)` → direct, typed and source-attributed links.
- `synonyms(sense_id)` → only targets of **direct explicit** `synonym` relations; no closure over a synonym graph, no hypernyms, no derivational roots.
- `approved_templates(sense_id, surface)` → only literal, reviewed templates whose source form, synonym relation and target inflected surface are all attested; consumers must separately call `render_approved`.
- `sense_index`, `surface_index`, `relation_index` → read-only precomputed data structures, not hidden scans. `source_sha256` → deterministic version-sensitive fingerprint of all entries and provenance declarations. `inventory` → separately recorded form/edge counts.

No implicit casefolding, lowercasing, stemming, lemmatization or Unicode normalization. For example, `Tornet` can be a proper name while `tornet` is a common-noun form. Real resources may require their own normalization policies, but the original bytes and offset identities cannot be altered by this library.

## Authored diagnostic contrasts

The accompanying `experiments/sense_lexicon/fixture.py` intentionally declares fictional/hand-authored relations to test safety; they are not published as independent linguistic truth:

| Form | Ambiguity | Allowed declared relation |
| --- | --- | --- |
| `bilade` | Car travel / break concrete | Only sense-specific verb paraphrases, with `ner till` or `upp` surface guards |
| `mus` | Animal / computer device | `datormus` only for device; `gnagare` is **broader**, not synonym |
| `doktor` | Physician / academic title | `läkare` only for physician; `forskare` **related** for academic, not automatically equivalent |
| `Tornet` / `tornet` | Name / common noun | Different exact lexical forms |
| `plockning` / `plocka` | Nominalization / verb | **derivational** relation, not automatically synonymous |
| A→B→C | Toy synonym chain | A→C is **not inferred** |

### Minimal integration

```python
# The fixture below is *toy-authored*; production consumers must provide
# appropriately licensed, validated lexical sense entries and word forms.
from experiments.sense_lexicon.fixture import build_toy
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, route_evidence, render_approved,
)

lexicon = build_toy()   # experiment demonstration only
doc = ContextDocument.from_text(
    "Jag bilade upp golvet och bilade ner till Europa."
)
first, second = doc.mentions("bilade")
assert len(lexicon.lookup("bilade")) == 2

candidates = (
    SenseCandidate("bila.travel", "körde bil"),
    SenseCandidate("bila.demolition", "mejslade"),
)
def votes(sense):
    # Explicit externally supplied test evidence, NOT inference by lexicon.
    return (EvidenceSignal(sense, "dep", "syntax", 2.2),
            EvidenceSignal(sense, "lex", "lexicon", 1.0))

left = route_evidence(doc, first, candidates, votes("bila.demolition"))
right = route_evidence(doc, second, candidates, votes("bila.travel"))
forms = (
    lexicon.approved_templates("bila.demolition", "bilade") +
    lexicon.approved_templates("bila.travel", "bilade")
)
out = render_approved(doc, (left, right), forms)
assert out.original == doc.text
assert out.derived == (
    "Jag mejslade upp golvet och körde bil ner till Europa."
)
```

The lexicon does **not** authorize a paraphrase solely because a synonym exists: the source form, target inflection, relationship type, predeclared surface constraints, sentence hash, and explicit sense decision must all be consistent. If templates conflict or none applies, WSD001 keeps the source unchanged. The example uses authored evidence and is not an independent WSD achievement.

## Reuse and performance

The lexicon builds a read-only index and a source fingerprint once, then exposes these derived results to every consumer. [Frozen lookup protocol](../experiments/sense_lexicon/LOOKUP_PROTOCOL_WSD003.md) and [measured results](../experiments/sense_lexicon/LOOKUP_RESULTS_WSD003.md) compare repeated source scanning with 10k lookups on a synthetic 1,500-form lexicon, including the cost of the initial index build. This measures a **lookup component**, not tokenizer/token count, compound semantic accuracy or end-to-end inference latency.

## Limits and next research

The toy forms are neither a licensed synonym lexicon nor a real-Swedish word-sense benchmark. A real system must acquire rights-cleared SALDO/Swesaurus/FrameNet-type external resources under their own respective conditions, map incompatible sense inventories explicitly, mark source versions and resolve context with independently evaluated POS/dependencies/contextual models. Do not equate embeddings, lemmas, hyperlinks or broad semantic relatedness with interchangeable synonyms. Release qualification additionally needs real sentences, source/lemma-disjoint testing, precision/recall/coverage, inflection correctness, Unicode invariants, uncertainty and distribution-shift calibration.
