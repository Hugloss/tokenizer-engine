# Abstention calibration (D8)

`src/tokenizer_engine/abstention.py`: coverage/accuracy curve over
scored validation decisions and threshold selection at a target
covered accuracy. Callers must supply validation data. The helper
rejects other declared splits and cannot verify where rows came from.
An unreachable target returns None, which decide treats as abstain-all.
Pass contract Score values and the selected CurvePoint to preserve the
score kind through selection and application. Raw numbers are supported
as a single unlabelled scale. Real calibration needs untouched
data per the D5 audit. Authored fixtures: `tests/test_abstention.py`.
