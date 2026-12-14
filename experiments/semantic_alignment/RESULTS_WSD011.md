# WSD011 — Audited sense alignment original qualification

**Status: PASS for an opt-in safety/correctness API, not heldout semantic
model accuracy.** Frozen protocol:
[PROTOCOL_WSD011.md](PROTOCOL_WSD011.md), first committed on
b9939da1efec9e87972b5283a44a3a44de478c5e before implementation.

## Source and verification

- Base main: 46775b5af0be7d551ab3317ad92b7f60e72b4f9b.
- Original implementation: src/tokenizer_engine/semantic_alignment.py
  (commit 5a5870b6e52aeadb3d2870de56d03cfc1fe4d2b2).
- Original tests: tests/test_semantic_alignment.py
  (commit 5628b2835a35650f452a91bada7efa3d82e8f44c).
- Original verified checkout: 97e59b8b0f8342e0805476751c0c7236b046550a.
- [GitHub Actions run 49400236059](https://github.com/Hugloss/tokenizer-engine/actions/runs/49400236059):
  **SUCCESS**, Python 3.11 Ubuntu.
- Verification command: python -m pip install . && python -m unittest
  tests.test_semantic_alignment tests.test_sense_lexicon
  tests.test_contextual_frames tests.test_sense_router -v.
- **50/50 PASS** across the 10 new WSD011 authored controls and 40 existing
  source/lexicon/context regression tests. No trained models, downloaded
  dictionaries, heavyweight CI or private source data.

## Observed authored safety controls

| Directly authored comparison | Expected and observed result |
| --- | --- |
| mus.device versus datormus.device | equivalent, direct reviewed synonym |
| Same attested mus.device meaning in two context documents | equivalent, exact sense identity |
| bila.travel versus bila.demolition (same original surface) | different, independently attested distinct senses |
| doktor.physician versus läkare.physician | equivalent, direct synonym, if exact original surface attested |
| doktor.academic versus forskare.academic | related_not_equivalent |
| mus.animal versus gnagare.animal | related_not_equivalent (broader class is not synonym) |
| plockning.noun versus plocka.verb | related_not_equivalent (derivational) |
| A->B and B->C reviewed synonym edges, A versus C | abstain; no inferred transitive relationship |
| mus.animal versus datormus.device without direct evidence | abstain; absence of link is not proof of distinct meaning |
| Unknown/untested sense or surface, failed context selection | abstain |
| Conflicting direct synonym and related edges | abstain |
| Stale original text SHA or forged mention | hard error |
| Reverse and bidirectional direct synonym edge | accepted only on direct attested edge; direction preserved |

Exact original documents are retained. The immutable comparison record
identifies two source SHA-256 values, source spans, the immutable lexicon
identity, selected senses, direct evidence edges, provenance and direction.
It performs no automatic rewriting or guessed morphological normalization.

## Important limits and follow-up

These tests inspect semantics of a **declared** toy lexicon and
**author-supplied sense decisions**. They are not a trained Swedish synonym
selector. Therefore 50/50 test success does not establish a numerical
accuracy improvement on SEM001, BENCH050, SweWiC WSD006 or any natural
publisher corpus; it is an API correctness/safety qualification.

A future independently labelled corpus must measure both per-occurrence
word-sense accuracy and conditional synonym/phrase replacement precision.
It should include compound lexicalization and metaphor/literal contrasts,
selective abstention, reviewer-agreed source identities and lemma/root/domain
disjointness. Preserve negative/failure cases. The temporary verification
workflow is removed before merging.
