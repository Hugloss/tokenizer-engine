# Negation scope features (F2)

`src/tokenizer_engine/negation.py`: Swedish negation cues (inte, ej,
aldrig, ingen/inget/inga, knappast, icke) with scope spans to clause
end, emitted as the contract's registered `negation.cue` /
`negation.scope` kinds. Feature evidence only — no polarity or
classification decision. `utan` is deliberately not a cue (usually
preposition/conjunction). Scope accuracy on gold is the open F2 gate;
authored fixtures in `tests/test_negation.py`.
