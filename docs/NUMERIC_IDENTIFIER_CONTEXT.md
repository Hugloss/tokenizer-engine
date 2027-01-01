# Explicit numeric identifier field context

Default technical identifier recognition remains heuristic. Pure digits,
dates, decimals and ordinary numeric strings do not become identifier
spans in free text. For an independently established structured identifier
field, pass the explicit keyword argument:

```python
from tokenizer_engine.identifiers import segment_preserving_identifiers

parts = segment_preserving_identifiers("000042", numeric_identifier_field=True)
assert len(parts) == 1 and parts[0].is_identifier
assert parts[0].surface == "000042"
```

The opt-in protects the full 1–128 ASCII digit surface without numeric
conversion or leading-zero removal. The same argument is supported by
`find_identifiers` and `identifier_annotations`; annotations distinguish
caller-supplied field identity from heuristic detection. Other values
retain the existing heuristic. The caller must not set the flag merely
because an unstructured token consists of digits.

Authored controls test explicit field context and preservation of normal
numeric prose, quantities, dates, times, decimals, Unicode and mixed codes.
This is not a free-text MPN detector, an independent precision measure on
real product descriptions, or a classification decision.
