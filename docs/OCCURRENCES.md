# Multiple target occurrences (D7)

`src/tokenizer_engine/occurrences.py`: every occurrence of a target
surface within a sentence is an independent mention (exact span, own sentence context,
registered `sense.mention` kind). No state is shared across
occurrences — the same surface may carry different senses in one
text, and D6/D8 ranking must decide per occurrence. Per-occurrence
gold accuracy remains open per the D5 audit. Authored fixtures:
`tests/test_occurrences.py`.
