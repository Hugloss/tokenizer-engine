# WSD013 — Auditable source boundaries and cue evidence overlap

**Purpose:** prevent reviewed source cues from crossing unrelated clauses,
lines or source words, and make duplicate/overlapping evidence visible
before a consumer claims independent support. This **is not a
trained word-sense disambiguation model**. It does not contain Swedish
cue dictionaries, infer synonyms, train embeddings, or change historical
source bytes.

## Default same-line boundary correction

WSD010's original `collect_cue_evidence(document, mention, rules)` and
`route_cue_evidence(...)` APIs remain available with one conservative
fix: a source cue can now cross only **same-line horizontal whitespace**
between neighboring original words. Tabs and nonbreaking spaces remain
valid; commas, punctuation, slashes, dashes, quotes, parentheses, NUL,
CR/LF, vertical tabs/form feeds, Unicode NEL, U+2028 and U+2029 stop the
local cue window.

For example, the original `bilade ner till Umeå` may retain two
reviewed, separately observed direction/destination cues. A source
`bilade ner\ntill Umeå` no longer treats `till` in another line
as a second source of evidence. Exact Unicode codepoint and UTF-8 byte
positions remain inspectable and unchanged in every `CueObservation`.
No original WSD010 44-case or WSD012 56-case archived prediction changed.

## Strict opt-in source-span audit

```python
from tokenizer_engine.contextual_cues import (
    CueRule, compile_cue_rules,
    audit_cue_span_overlap, route_nonoverlapping_cue_evidence,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import ContextDocument

# Two distinct reviewer labels are NOT evidence of two distinct source words.
rules = compile_cue_rules((
    CueRule("bilade", "drive", ("ner",), "after", 6,
            "source_alias_a", "reviewer_a"),
    CueRule("bilade", "drive", ("ner",), "after", 6,
            "source_alias_b", "reviewer_b"),
    CueRule("bilade", "demolish", ("upp",), "after", 6,
            "demolition", "reviewer_c"),
))
document = ContextDocument.from_text("Eva bilade ner.")
mention, = document.mentions("bilade")
candidates = (
    SenseCandidate("drive", "travel by car"),
    SenseCandidate("demolish", "break up a floor"),
)

audit = audit_cue_span_overlap(document, mention, rules)
assert len(audit.observations) == 2  # all original evidence preserved
assert len(audit.accepted) == 1      # same source cue counted only once
assert len(audit.suppressed) == 1    # rejected, not silently deleted
assert audit.conflicting == ()
assert audit.document_sha256 == document.sha256

# Original WSD001 min_sources=2 remains unchanged. One accepted source
# token cannot force a selected meaning with two differently named families.
result = route_nonoverlapping_cue_evidence(
    document, mention, candidates, rules
)
assert result.chosen_sense is None
assert result.abstained
assert result.audit == audit
```

The `CueSpanAudit` and `RoutedNonoverlappingCueDecision` records are
immutable public dataclasses that can be retained or pickled by a
consumer. All original observations, accepted source support,
suppressed duplicates and competing-sense conflicts are retained
alongside exact source/rule SHA256 fingerprints and the original
source mention.

The audit groups every pair of original codepoint cue spans that
overlap, including *transitive* overlap chains. A single-sense
component retains only its strongest reviewed observation, with
longer cue phrases preferred for equal strengths. A component
asserting two incompatible sense IDs suppresses **all** of its
claims. Adjacent spans without overlapping codepoints remain
separate. No matched cue source is copied or normalized.

## Independence and compatibility boundaries

**Disjoint source spans are necessary, not sufficient, for genuinely
independent semantic support.** In a phrase such as `bilade ner till
Umeå`, the distinct words `ner` and `till` can still describe
one correlated travel construction. The original WSD001 evidence
families remain caller-provided declarations and require source
review. This opt-in adapter only demonstrates that two votes
did not reuse the **same exact source characters**.

`route_nonoverlapping_cue_evidence` intentionally does **not**
accept `extra_signals` without independent source validation. To
combine WSD008 contextual frames, external terminology models, a
licensed SALDO sense graph or another provider, the caller must
independently verify and disclose overlapping evidence and then
invoke original `route_evidence` with responsibly grouped families.
The WSD010 original `route_cue_evidence` still supports
`extra_signals` for explicitly qualified callers; it does not
claim a cross-provider span independence proof.

Neither method authorizes text rewriting, a transitive synonym
relationship, an inferred compound sense or an automatic
metaphor paraphrase. WSD011 direct-only synonym alignment and WSD009
reviewed whole-phrase expansion remain separate opt-in workflows.

## Frozen benchmark and negative evidence

WSD013 preregistered 38 authored counterfactual cases and four
rule groups **before modifying the WSD010 source**. Its original
same-source WSD010 baseline produced 17 false selections across
vertical/punctuation gaps and four from repeatedly counted same
source words or overlapping/conflicting cue components. The
new corrected default passed **38/38 boundary safety controls**;
the opt-in strict adapter passed **38/38 nonoverlap controls**.
All **12/12** horizontal positive examples and both original
44-case WSD010/56-case WSD012 output digests remained unchanged.
The source-pinned two-hash-seed candidate
[run #49470244785](https://github.com/Hugloss/tokenizer-engine/actions/runs/49470244785)
passed **190/190 focused test executions**.

Read the [frozen protocol](../experiments/source_disjoint_cues/PROTOCOL_WSD013.md),
[full results and exact failures](../experiments/source_disjoint_cues/RESULTS_WSD013.md),
[seed-0 unfiltered original baseline](../experiments/source_disjoint_cues/legacy_013_seed0.json),
[seed-123 original baseline](../experiments/source_disjoint_cues/legacy_013_seed123.json),
[seed-0 candidate receipt](../experiments/source_disjoint_cues/receipt_WSD013_seed0.json),
[seed-123 candidate receipt](../experiments/source_disjoint_cues/receipt_WSD013_seed123.json)
and [independent source/score auditor](../experiments/source_disjoint_cues/audit.py).
All cases are first-party authored **safety assertions**, not a
blind, external, licensed or linguistically adjudicated Swedish
accuracy sample. No general WSD, synonym, compound quality,
performance or production language-model conclusion follows.
