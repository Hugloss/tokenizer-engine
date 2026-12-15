# WSD018 — Real Swedish binary WiC vote portfolio: negative accuracy gate

**Administrative evidence identity:** the original 500 DEV/1000 TEST
portfolio run, model code and source receipts were first measured under
historical WSD015 as pinned in Git. An **independent** source-qualified
WSD015 recall-guard study subsequently merged from PR #97; this
separate Boolean portfolio study is now **WSD018**, solely to avoid
colliding primary research IDs. The original LZMA/base64 archives
(`original_WSD015_seed0.json.xz.b64` and
`original_WSD015_seed123.json.xz.b64`), original numeric
`original_manifest_WSD015_seed*.json` files and all case-level
outcomes are byte-identical to their source commits. The new
`receipt_WSD018_seed*.json` wrappers identify the canonical
study and link to that exact historical evidence. See
[AMENDMENT_WSD018_01.md](AMENDMENT_WSD018_01.md); this is not
another model evaluation or a new preregistration.

**Outcome: no ensemble or agreement-gated challenger qualified for
promotion.** The original WSD014 character-context predictor remains
the selected source reference. This is a fixed, exploratory
**reanalysis of already observed test labels**, not a new
source-disjoint or prospective Swedish language model experiment.

## Original preregistration, source and measured checkout

The [WSD018 protocol](PROTOCOL_WSD018.md) was committed at
`6cdbf5ed9f0ab3a3152929986f391f329574b8ae` **before** the new
portfolio implementation, individual outcome analysis or model
selection. Base main:
`ed8c88179b95186cfa74e7bd6b097f3282c98e80`.

Source: WSD014's independently archived **redacted** SweWiC 2.0
(2023, Bouma / Språkbanken; DOI 10.23695/cxtk-xe95;
original publication CC BY-SA 4.0) per-case original model decisions.
The exact original test and dev source Git blobs are recorded in the
protocol; the publisher ZIP is **not downloaded or republished**
in this study. No actual source sentences, lemma text, private
learning-knowledge-bank records, trained weights or continuous
similarity scores are committed.

Original WSD014 source redacted test/DEV trace digests:
- DEV 500: `358dd3dd537fd397b3009f6e96441c6f4f9b06285878994589f5d148e6ed50cb`.
- TEST full 1000: `5f59ad002a2a5b9b5bb5c6d318cbf90e8aaaef3dc2c96143a326f8ee26c2d17a`.
- Clean TEST excludes only publisher duplicate `test:455`,
  leaving **999 original cases**, 500 same sense / 499 different.
- Original measured WSD018 source checkout:
  `551e83ea0dbb29b8991266d0350516fd7d7eef05`.

[**Original two-hash-seed GitHub Actions #49475451395**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49475451395)
**SUCCESS** on Python 3.11.18, both hash seeds 0/123, 55/55
focused source/model/evaluator tests per seed. All **1,500**
original DEV+TEST portfolio decisions match between independent
runs, complete original prediction set SHA256:
`aa96430ad5cbaadb3986b605a4b25c57c3bbbfbdc2a9bcd49f65aa8cc21a14f8`.

Two full-original LZMA/base64-encoded archives preserve every original
case ID, gold Boolean, model-vote Boolean, portfolio vote,
abstention reason and case-vote SHA256:
[seed 0](original_WSD015_seed0.json.xz.b64) and
[seed 123](original_WSD015_seed123.json.xz.b64).
Their paired source/metric/DEV-selection
[seed-0](original_manifest_WSD015_seed0.json) and
[seed-123](original_manifest_WSD015_seed123.json) original numeric
manifests retain the complete source metadata and exact results.
[Canonical WSD018 seed-0](receipt_WSD018_seed0.json) and
[seed-123](receipt_WSD018_seed123.json) wrappers bind the unique
research identity to those unchanged original files. The
compression is **lossless**, with explicit independent decoded-source
checks, not a way to omit negative cases.

## Frozen development-only candidate admission

The eight fixed portfolios use exactly the same original three
WSD014 predictor decisions on all cases, without gold ever reaching
`prepare_binary_votes` or `.decide`. Three full-coverage
alternatives compete with B1 char-IDF: positive union, positive
intersection and simple majority. Two further portfolios abstain
on disagreement but cannot qualify as full-coverage replacements.

| Policy | DEV correct / 500 | DEV same TP / 250 | DEV false positives / 250 |
| --- | ---: | ---: | ---: |
| B0 word reference | 273 | 45 | 22 |
| **B1 character reference** | **285** | **50** | **15** |
| B2 50/50 score blend | 282 | 51 | 19 |
| Positive union (OR) | 281 | 57 | 26 |
| Positive intersection (AND) | 277 | 38 | 11 |
| Three-vote majority | 282 | 51 | 19 |
| Three-vote unanimity (abstains) | 262/500, 466 selected | 38 | 11 |
| Word/character agreement (abstains) | 262/500, 466 selected | 38 | 11 |

An eligible candidate had to beat B1 by at least **5 correct / 500**,
add at least **10 same-sense true positives** and introduce at
most **10 additional false positives**; none passed. The frozen
DEV selector therefore retained `char_reference`. TEST results
did **not** enter this decision.

## Exact clean publisher test outcome: full 999 denominator

| Fixed prediction policy | Correct / 999 | Same meaning TP / 500 | Different meaning TN / 499 | False positives | Abstained |
| --- | ---: | ---: | ---: | ---: | ---: |
| B0 word-IDF | 542 (54.25%) | 93 | 449 | 50 | 0 |
| **B1 character-IDF** | **569 (56.96%)** | **109** | **460** | **39** | **0** |
| B2 fixed 50/50 blend | 555 (55.56%) | 95 | 460 | 39 | 0 |
| OR across three | 567 (56.76%) | **130** | 437 | **62** | 0 |
| AND across three | 544 (54.45%) | 72 | 472 | 27 | 0 |
| Majority | 555 (55.56%) | 95 | 460 | 39 | 0 |
| Unanimity | 509 (50.95% full denominator) | 72 | 437 | 27 | **93** |
| Word/char agreement | 509 (50.95% full denominator) | 72 | 437 | 27 | **93** |

**Negative result:** OR detects **21 additional same-sense pairs**
(130 vs 109, recall **26.0% vs 21.8%**), but also introduces
**23 additional false positives** (62 vs 39, false-positive rate
**12.42% vs 7.82%**). It therefore **loses two net correct
predictions** versus the B1 reference (567 vs 569). The original
low same-sense recall remains a serious unsolved quality problem,
not a reason to silently change the original test threshold.

Unanimity selected **906/999 (90.69% coverage)** with
**509/906 = 56.18% selected accuracy**, below B1's
**569/999 = 56.96%**. It abstained on 58 same-sense and
35 different-sense cases; 93 abstentions were **not dropped**
from the original full 999-case denominator. Agreement selective
abstention did not meaningfully improve precision or accuracy.

### Why these three models are not independent

A structural **post-result interpretation**, consistent with
the original fixed WSD014 threshold policy:

Let W be the word-IDF cosine score, C the character-IDF score,
and B = (W+C)/2 be the fixed blend. All three are classified by
the **same threshold 0.05**. Whenever W and C agree, B must
agree with them, because a convex average remains on their
shared side of the threshold. When W and C disagree, B selects
one of their two Boolean classes. Consequently:

- **Majority(W,C,B) = B** for every case under the identical
  fixed threshold, explaining the exact 555/999 parity.
- **Unanimity(W,C,B)** selects exactly when W and C agree;
  its decisions therefore equal `word_char_agreement`,
  explaining the exact 906/999 common coverage.

This dependence is stronger than ordinary correlation: **the
third classifier is an algebraically derived feature of the first
two scores**, not an independent extra source of semantic
knowledge. A three-model "vote" must not be represented as three
independent model opinions. The original source-trace and
prediction fingerprint preserve this conclusion, not just
headline accuracy.

## Outcome and scientific decision

The source-neutral opt-in `tokenizer_engine.binary_vote_portfolio`
package exposes immutable, pickle-compatible original named votes,
a one-pass prepared decision snapshot, explicit vote/source
fingerprints and fully inspectable yes/no/abstain decisions.
No model/provider vote is silently counted from a missing
`None` value, no gold is accepted by the predictor, and
none of the eight policies alters WSD014's existing public API.

**Retain the original B1 experimental reference; do not promote
any ensemble or selected-only statistic as a learned accuracy
improvement.** All original 500 DEV, full 1000 TEST and
clean 999 TEST outcomes, source hashes and negative evidence
are archived; the [independent audit](audit.py) and
[corruption tests](test_audit.py) recompute each class numerator,
class denominator, selected-only correctness, policy vote and
DEV-only admission from raw source, without fitting or importing
the WSD018 predictor.

Most importantly, WSD014 TEST labels had **already been examined
before WSD018**; no amount of additional auditing turns this
reanalysis into an independent blind test. Train Wiktionary versus
DEV/TEST SALDO domain shift and unproven lemma/source disjointness
remain. These are **binary same/different Swedish usage** results,
not predictions of compound meaning, metaphors, idioms,
sense-specific synonym or valid paraphrase expansion. Actual
progress now needs independently annotated, rights-cleared,
source-disjoint data or a genuinely independent technique whose
quality is frozen and assessed before unseen labels are consulted.
No speed, memory, vLLM throughput or causal-LM loss improvement
is claimed.
