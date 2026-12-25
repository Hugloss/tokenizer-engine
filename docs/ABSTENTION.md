# Abstention calibration (D8)

`src/tokenizer_engine/abstention.py`: coverage/accuracy curve over
scored validation decisions and threshold selection at a target
covered accuracy. Selection is validation-only by construction —
there is no helper for choosing a threshold on test data. An
unreachable target returns None (abstain-all), never a silently
lowered target. Scores keep their producer's labelled kind and are
never treated as probabilities. Real calibration needs untouched
data per the D5 audit. Authored fixtures: `tests/test_abstention.py`.
