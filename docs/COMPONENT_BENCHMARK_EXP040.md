# EXP040 — Complete UTF-8 source-coordinate constructor

**Component:** standard-library `ContextDocument.from_text`, an immutable
source document's SHA256, word extraction and full codepoint-to-byte offsets.
**Result:** positive source-controlled, experiment-only; no LM/model quality
claim. Both 2-CPU original hashseed jobs passed the previously frozen
**>1.05× in every class** gate.

| Frozen authored source type | Python 3.11.18 seed 0 | Seed 123 |
| --- | ---: | ---: |
| ASCII | **1.0882×** | **1.0920×** |
| Swedish | **1.1640×** | **1.1601×** |
| Multibyte-heavy | **1.0753×** | **1.1294×** |
| Mixed | **1.1329×** | **1.1200×** |

**Exact work and source controls:** legacy `ContextDocument.from_text`
versus a source-only `ord(char)` width loop and local byte accumulator.
The original UTF-8 validation, word regex, SHA256, source casefolding,
index maps, mention lookup and all public values are unchanged. Source
input hashes are reused from the independent historical EXP038 fixture,
with all four original input cases checked by complete output equality.
Original canonical checkout: `7dbff793d0bb5626e85bf72e6ec9c65e7c9b14d1`.
Job 0 / 123; exactly two CPU affinity cores per job; nine paired rounds
per case, all **144 raw values** and all audit pins preserved.

[Protocol](../experiments/ordinal_utf8_offsets/PROTOCOL_040.md),
[full original results](../experiments/ordinal_utf8_offsets/RESULTS_040.md),
[complete canonical receipt](../experiments/ordinal_utf8_offsets/receipt_040.json),
[independent receipt auditor](../experiments/ordinal_utf8_offsets/audit.py)
and [GitHub run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49383282946).
The earlier nonidentical source-label run is retained separately, not
selected, pooled, or retroactively relabeled.

**Limits:** 4 fictional input classes, hosted 2-core Python 3.11 only;
no measured peak memory, actual model training or inference, real Swedish
morphology, language-model tokenization, or word-sense accuracy. The
original EXP038 failed multibyte-byte-lead study remains intact.
Production constructor adoption requires separate integrated regression
qualification and review. Do not rank with model or token-count metrics.
