# Spelling variants as separate lexical evidence (EXP051)

Use the opt-in spelling index for approximate **candidate retrieval**, not
automatic correction, legal entity resolution, or classification. Keep exact
input and UTF-8 bytes separately; pass candidate spellings to the existing
compound and contextual sense components only as additional hypotheses.

```python
from tokenizer_engine.spelling_variants import (
    SpellingVariantIndex, swedish_variant_keys,
)

index = SpellingVariantIndex(
    ["Örnar", "Växthuset", "hjul", "jul", "verk", "värk"],
    key_builder=swedish_variant_keys,
)
result = index.lookup("W3xthuset")
assert result.original == "W3xthuset"
assert result.candidates[0].form == "Växthuset"
assert result.trusted_form is None
```

- Original exact spelling has precedence. NFC and optionally casefolded
  identical forms are trusted only when unambiguous. For parts and units use
  `fold_case=False` or a separately maintained identifier inventory.
- A reviewed alias maps directly to one or more exact vocabulary forms.
  Only a single unambiguous reviewed alias can be trusted, and it cannot
  override a literal or normalized exact match. Alias chains are not inferred.
- Heuristic matches are always untrusted, even if unique. The two Swedish-style
  key channels explain their applied edits independently for each surface.
  They are not IPA, a complete pronunciation model, or a semantic model.
- Equal phonetic/orthographic keys may have distinct meanings: `hjul/jul`,
  `värk/verk`, `häl/hel`, `sätt/sett`. Names with different legal identities
  may sound identical; no automatic entity linking is provided.
- A single interior 3 in a sufficiently long Swedish-letter form is considered
  as a possible stylization. Even apparently word-like part IDs can collide;
  callers should use a separate exact identifier path when available.
- The generic index works without a language profile and accepts caller-defined
  deterministic key builders. The vocabulary and aliases can remain private.
  Consumers should not log sensitive candidate spellings. Candidate count and
  truncation are explicit; no hidden global cache or vocabulary rescan.
- Unsupported spellings and missing candidate vocabulary are normal abstentions.
  No typo-distance, full pronunciation dictionary, transliteration, or
  context-based homophone selection has been validated here.

The original protocol and replay are in
[experiments/spelling_variant_evidence](../experiments/spelling_variant_evidence/).
