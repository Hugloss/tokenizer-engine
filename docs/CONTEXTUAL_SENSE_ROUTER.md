# Contextual sense routing and conservative expansion (WSD001)

`tokenizer_engine.sense_fusion` (merged EXP012) is a source-neutral vote aggregator with explicit abstention. `tokenizer_engine.sense_router` (WSD001) adds **document identity**, **provider-family collapse** and **grammatically approved surface-form replacement** without changing or invalidating EXP012's source-anchored receipt.

## Division of responsibilities

- **Reversible tokenizer**: preserves the original exact UTF-8 bytes and codepoint/byte offsets; does not decide semantic sense.
- **Compound alternatives**: a lexicon or BPE/Unigram/SentencePiece provider may propose possible segmentation. Treat its output as evidence, not truth.
- **Morphology**: a separately licensed resource may propose lemmas, linking elements, POS and possible lexical sense IDs. Do not lose the original surface (e.g. `bilade` -> `bila` is *not* enough to distinguish meanings).
- **Context providers**: syntactic roles, a sense dictionary, semantic embeddings, a trained contextual classifier or an external predictor may return `EvidenceSignal` records. Do not count three related statistical tokenizers as three independent senses; annotate their shared `family`.
- **Evidence fusion**: all raw and family-collapsed evidence and candidate scores remain visible. Explicitly abstain on low support, insufficient distinct families or competing meanings. Weights are uncalibrated heuristics.
- **Expansion policy**: a meaning choice does NOT imply a safe synonym replacement. Only independently reviewed surface-form templates are considered; no automatic lemma inflection or invented synonyms.
- **Downstream consumer**: may use senses/synonyms as features for classification or retrieval, while retaining the original text. Generative model improvements require separate causal evaluation.

## Minimal example

```python
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate,
    route_evidence, render_approved,
)

source = "Jag bilade upp golvet och bilade ner till Europa."
document = ContextDocument.from_text(source)
left, right = document.mentions("bilade")
candidates = (
    SenseCandidate("travel", "körde bil"),
    SenseCandidate("demolition", "mejslade"),
)
def signals(sense_id):
    return (
        EvidenceSignal(sense_id, "dependency", "syntax", 2.2),
        EvidenceSignal(sense_id, "lexical", "lexicon", 1.0),
    )

decisions = (
    route_evidence(document, left, candidates, signals("demolition")),
    route_evidence(document, right, candidates, signals("travel")),
)
templates = (
    ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
    ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
)
result = render_approved(document, decisions, templates)
assert result.original == source
assert result.derived == (
    "Jag mejslade upp golvet och körde bil ner till Europa."
)
assert all(record.applied for record in result.records)
```

This example **supplies the intended senses as test evidence**. It is not a Swedish sentence parser. To handle an unfamiliar sentence, a caller must provide independently obtained sense evidence. If it is absent or conflicting, the router abstains. The tokenized source is never rewritten by this API: the derived paraphrase is a separate, optional artifact.

## Safety and versioning

1. Build one `ContextDocument` per source text. It tokenizes word spans once and precomputes all UTF-8 byte offsets, so repeated occurrences reuse the same derived metadata.
2. Keep provider `family` meaningful. Families are declared by a consumer and **not** guaranteed statistically independent. Fusing correlated providers may still exaggerate support if mislabeled.
3. `route_evidence` returns the input document SHA-256, full raw provider signals, the one-vote-per-family reduction and the source-neutral `SenseDecision`. A changed sentence invalidates old decisions even when the matched word still sits at the same offset.
4. `ExpansionTemplate` matches the exact text of the occurrence, and optionally requires literal consecutive following words in the same punctuation-free span. This is **only a local surface guard**, not a guarantee of syntactic/semantic correctness.
5. Rendering rejects stale, repeated or overlapping decisions and malformed templates. A selected sense with no suitable template, or conflicting templates, produces the unchanged original occurrence with an explicit reason.
6. Both codepoint offsets and UTF-8 byte offsets of approved rewritten spans are returned. This API is not grapheme-cluster-aware. The original source is maintained separately and losslessly.
7. Approved templates and lemma/synonym resources must have documented provenance and licensing. A synonym is **sense-specific** and must not automatically be applied to every occurrence of a homograph.

## Evaluation roadmap (not claims)

The authored EXP012 benchmark remains immutable. WSD001 verifies engineering invariants rather than training or claiming more Swedish-language accuracy. A separate preregistered dataset is required to evaluate held-out WSD and synonym precision, expected utility of selective expansion, morphological inflection, OOV compounds and calibration. Recommended arms: no expansion, unconditional expansion, lexical-only, syntax-only, contextual embedding, and multi-family fusion, preserving explicit abstention/negative results. Train only on the training cohort; tune risk thresholds on validation; keep the untouched test cohort and data-source/lexeme exclusions independent.

**Repo boundaries:** tokenizer-engine owns reusable source-neutral APIs, not SNI/NACE business labels or proprietary example corpora. Classification-engine and other consumers provide their own use-case evaluation. The existing EXP012 receipt is source-hashed and must not be silently rewritten when improving the router.
