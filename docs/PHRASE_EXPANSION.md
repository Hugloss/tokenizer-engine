# WSD009 — Whole-phrase meaning expansion with original-text guards

The historical WSD001 `render_approved` replaces **only the focused word**. This is appropriate for independently reviewed one-word paraphrases but cannot safely rewrite an idiom such as `kastade in handduken`: substituting just `handduken` produces `kastade in gav upp`. Some metaphors similarly require consuming prepositions or surrounding words for grammatical output.

`tokenizer_engine.phrase_expansion` provides an **opt-in** renderer that can replace the full reviewed phrase. It does **not** infer a word sense, detect idioms automatically, create synonym dictionaries, parse dependencies, or certify semantic equivalence. The caller supplies an independently selected `RoutedDecision` and reviewed `PhraseExpansionTemplate` declarations.

## Example: distinguish two occurrences

```python
from tokenizer_engine.phrase_expansion import (
    PhraseExpansionTemplate, CompiledPhraseTemplates, render_phrases,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument, EvidenceSignal, route_evidence

document = ContextDocument.from_text(
    "Hon kastade in handduken och avslutade projektet."
)
mention, = document.mentions("handduken")
candidates = (
    SenseCandidate("give_up", "gav upp"),
    SenseCandidate("towel", "handduk"),
)
# Demonstration-only supplied evidence, NOT inferred from the text:
signals = (
    EvidenceSignal("give_up", "reviewed_syntax", "syntax", 2.2),
    EvidenceSignal("give_up", "reviewed_lexicon", "lexicon", 1.0),
)
decision = route_evidence(document, mention, candidates, signals)
templates = CompiledPhraseTemplates((
    PhraseExpansionTemplate(
        "give_up", "handduken", "gav upp",
        phrase_before=("kastade", "in"),
        required_after=("och", "avslutade"),
        source="authored-review",
    ),
))
result = render_phrases(document, (decision,), templates)
assert result.original == document.text
assert result.derived == "Hon gav upp och avslutade projektet."
assert result.records[0].original_span.surface == "kastade in handduken"
assert result.records[0].applied
```

## Explicit phrase semantics

`phrase_before` and `phrase_after` are ordered **consumed original words**, with the focused word between them. The replacement covers that complete span, not merely the head word. `required_before` and `required_after` are **matching-only guards** on words immediately outside the consumed span. All four sequences use exact, case-sensitive original word surfaces (including Swedish å/ä/ö), with nonempty same-line whitespace gaps; punctuation, CR/LF, Unicode NEL/LINE/PARAGRAPH separators and paragraph boundaries break the match. Other horizontal Unicode spacing, including nonbreaking spaces, remains byte-exact. Missing guards keep the original text, even when an external sense predictor supplied an incorrect meaning.

Every phrase is anchored to an existing, whole-word `ContextDocument` mention and a source-hashed `RoutedDecision`. The output is a **separate derived string**; the original reversible UTF-8 bytes and source index remain unchanged. `PhraseRewriteRecord` exposes the anchor, consumed original span, applied/rejected reason, template source and old/new Unicode and UTF-8 byte coordinates. `CompiledPhraseTemplates` publishes immutable, source-fingerprinted exact-sense indexes; a consumer can reuse it without hidden rescans of the whole template source. No global cache is introduced.

Abstentions, unmatched templates and mutually conflicting matching templates retain the original. Overlapping phrase replacements and repeated anchors raise rather than silently choose a winner. Replacing a full idiom does **not** imply that its reviewer-approved paraphrase fits every possible context: guards are conservative surface checks, not a syntax parser. A context model must still learn when to choose or abstain.

## Semantic-quality study boundary

WSD009 tests **engineering correctness conditioned on explicitly supplied senses**. It compares grammatical full-phrase output against the historical head-only renderer on first-party, newly authored Swedish examples. Those fixtures are **not held-out Swedish model evaluation**, and do not measure independently inferred WSD accuracy, synonym precision on a real corpus, metaphor detection or compound-boundary F1. The next study needs independent, rights-cleared examples with lexeme/source-disjoint splits, annotated full phrase spans, alternative plausible senses, inflection review and unconditional-vs-selective risk reporting. Keep all private knowledge-bank texts, IDs, answers and annotations out of this public repository and GitHub Actions.

See [the frozen engineering protocol](../experiments/phrase_expansion/PROTOCOL_WSD009.md) and [the verification report](../experiments/phrase_expansion/RESULTS_WSD009.md).
