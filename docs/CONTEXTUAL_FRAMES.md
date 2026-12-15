# WSD008 — Context frames for compounds, figurative uses and synonyms

This is an **accuracy-first, opt-in evidence adapter**, not a trained Swedish
model. It produces sentence-bound EvidenceSignal objects for independently
reviewed, *sense-specific* patterns, retains negative/ambiguous results, and
does not edit original words or make unapproved synonym substitutions.

## Where it fits

Text -> existing reversible word spans / compound analyses ->
**reviewed contextual frames** -> WSD001 evidence fusion and abstention ->
WSD003 direct-only sense graph -> optional WSD001 approved paraphrase copy.

Three distinct operations remain distinct:

1. **Compound structure**: the existing analyzer recognizes plausible parts,
   including linking letters, but does not know their intended semantic
   relationship. Optional compound_lexemes in a frame can verify a reviewed
   interpretation against a **nonabstained, exact-byte** analysis. A known
   whole-word collision fails closed.
2. **Metaphor and idiom evidence**: bounded ordered tokens before/after a
   focus word can skip a small number of intervening words. Punctuation and
   line breaks stop the match; cues and blockers test nearby context. Matching
   a phrase does not establish that it is always idiomatic.
3. **Synonyms**: SenseLexicon remains the only approved graph for direct
   sense-specific rewrites. A frame's sense must be checked against the
   caller's attested sense candidates. Related, broader and transitive paths
   are not automatically synonyms. Inflected replacements require separately
   reviewed target surface forms and explicit templates.

## Basic usage

~~~python
from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
from tokenizer_engine.sense_router import ContextDocument

source = "first-party:reviewed-example"
frames = ContextFrameIndex((
    ContextFrame(
        "travel:ner-till", "bila.travel", "bilade", "syntax_review",
        source, after=("ner", "till"), strength=2.2,
    ),
    ContextFrame(
        "demo:upp-floor", "bila.demolition", "bilade", "syntax_review",
        source, after=("upp",), cue_after_any=("golvet", "badrumsgolvet"),
        strength=2.2,
    ),
))
document = ContextDocument.from_text(
    "Jag bilade ner till Europa, men min bror bilade upp golvet."
)
first, second = document.mentions("bilade")
travel = frames.match(document, first)
demo = frames.match(document, second)
assert travel.matched_senses == ("bila.travel",)
assert demo.matched_senses == ("bila.demolition",)
assert travel.document_sha256 == document.sha256
assert travel.frames_sha256 == frames.source_sha256
assert len(travel.signals) == 1
~~~

Both examples create **one declared evidence family**. By default,
route_evidence requires **two supporting families** to select a sense; it
will abstain from these single-family hints. Changing min_sources=1 is an
explicitly weaker policy suitable only for authored demonstrations, not a
validated production semantic-accuracy threshold. Frame-hit counts must not
be mistaken for independent sources: repeated hits from one family collapse
to one strongest signal. If different senses match, the result records
reason="conflicting_senses" and returns **zero** selection signals.

Every match checks the exact original TextSpan against ContextDocument.
The original source text, UTF-8 bytes and codepoint boundaries are not
changed; optional downstream rewrites create a separate audited string.
Frame matching is exact-case by design: no lemmatization, NFC/casefold
normalization or grammatical parser is hidden in the API.

## Supported and unsupported controls

| Supported | Not supported / must come from a consumer |
| --- | --- |
| Exact Unicode word anchors, 0–3 skipped tokens between anchors | Part-of-speech or dependency parsing |
| Before/after nearby cues and blockers (1–16 words) | Long-range document/world knowledge |
| Word-level repeated-mention isolation | Unseen metaphor recognition from embeddings |
| Hard punctuation and newline boundaries | Automatic negation scope beyond explicit blockers |
| Reviewed compound lexeme constraint over safe morphology | Semantic compositionality from parts alone |
| Inspectable source, frame IDs, matched senses and provider families | Probabilistic confidence or calibration |
| Conflict / unknown / known-whole abstention | Automatic synonym closure or inflection generation |

A gapped review rule for *kastade han in handduken* may require
before=("kastade", "in"), max_gap=1 and a separately reviewed cue_after_any.
This avoids equating a physical towel with giving up solely because its
nearby words form the same surface pattern. Rules can still be wrong outside
their review domain; annotation and proper independent evaluation are required.

## WSD021 — One occurrence must not borrow another occurrence's cue

The original WSD008 context-frame matcher had a source-locality gap:
when two occurrences of the **same word** were present without punctuation
on one line, cue/block windows and gapped `before`/`after` anchors
could cross the second occurrence. This could select a wrong
sense, introduce an unrelated conflict, or suppress a valid frame.

WSD021 corrects this by treating another **casefold-identical
original focus occurrence** as a hard evidence boundary. The
existing exact-case frame lookup, reviewed cue inventories,
punctuation/Unicode gap rule, UTF-8 original offsets, legitimate
other words and ordered-anchor backtracking all remain unchanged.

~~~python
from tokenizer_engine.contextual_frames import ContextFrame, ContextFrameIndex
from tokenizer_engine.sense_router import ContextDocument

source = "first-party-reviewed-WSD021"
frames = ContextFrameIndex((
    ContextFrame(
        "travel", "drive", "bilade", "motion", source,
        cue_after_any=("ner",),
    ),
    ContextFrame(
        "construction", "demolish", "bilade", "motion", source,
        cue_after_any=("upp",),
    ),
))
document = ContextDocument.from_text(
    "Eva bilade ner till Lund och Bo bilade upp köksgolvet."
)
first, second = document.mentions("bilade")
assert frames.match(document, first).matched_senses == ("drive",)
assert frames.match(document, second).matched_senses == ("demolish",)
~~~

The example above is **a reviewed frame-evidence match only**,
not a trained model's prediction or an independent semantic sense
gold label. Both frames share one declared evidence family and
WSD001's normal `min_sources=2` policy still abstains rather than
treating either example as proven by two independent sources.
The WSD009 whole-phrase renderer and WSD011 direct-only synonym
relations remain separately reviewed and opt-in.

The source-frozen [WSD021 original vs corrected 36-case results](../experiments/mention_local_frames/RESULTS_WSD021.md)
document **22/36→36/36** authored evidence-locality
agreement, including prevention of nine false matches, four
unjustified conflicts and one false blocker veto. Two original
seeded full-result archives and an independent exact-source auditor
preserve all failures; this does **not** measure real Swedish
compound, metaphor, idiom or synonym accuracy. See the
[frozen protocol](../experiments/mention_local_frames/PROTOCOL_WSD021.md)
and [auditor](../experiments/mention_local_frames/audit.py).

## Accuracy evidence and next experiment

The new tests are **authored functional/oracle controls**: they check
correctness and fail-closed behavior on specified language patterns. They
are not held-out generalization. In particular, passing all tests does not
constitute a Swedish idiom/synonym/compound accuracy improvement.

For broader evidence, build **new** expression/source-disjoint splits,
with gold categories for exact compound segmentation plus compositional
relation, literal vs figurative usage, synonym *sense* equivalence,
inflection correctness and abstention. Report macro accuracy by phenomenon,
coverage, false confident rewrites and paired differences against frozen
baselines. Avoid tuning on the already observed SweWiC WSD006/WSD007 clean
test. Its best published value is only 542/999 (54.25%) for a *binary
same-sense pair task*, not generative LM or source-span sense-ID accuracy.

Candidate independently licensed sources for future adapters (no data
vendored or downloaded by this package):
- [SALDO](https://sprakbanken.se/en/resources/saldo) — Swedish
  morphology/sense inventory; publisher lists CC BY 4.0.
- [Swesaurus](https://sprakbanken.se/en/resources/swesaurus) — fuzzy
  synonym sets; source explicitly warns that transitive synonym closure can
  yield enormous unreliable clusters.
- [SweFN 2.0](https://sprakbanken.se/en/resources/swefn-2-0) — frame
  semantics plus manually annotated Swedish examples; CC BY 4.0.
- [WordNet–SALDO](https://sprakbanken.se/en/resources/wordnet-saldo-2-0)
  — updated 2026 sense links; CC BY 4.0.

**Do not turn associative SALDO links into verified direct synonym edges,
or use third-party corpus/test sentences without source identity, license,
and the appropriate attribution and share-alike review.**

Implementation source: src/tokenizer_engine/contextual_frames.py.
Predeclared [protocol](../experiments/contextual_frames/PROTOCOL_WSD008.md)
and focused [authored tests](../tests/test_contextual_frames.py).
