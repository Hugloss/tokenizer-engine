# WSD012 — Prior-public BENCH046 transfer without changing WSD010 cue rules

**Outcome: source-pinned, unchanged-rule transfer reveals substantial
coverage limits, not new independent semantic accuracy.** The original
WSD010 controlled 44-case accuracy is **not** a generalizable estimate
for the existing BENCH046 source. No source implementation, reviewed
rule, threshold, challenge label or prior historical receipt was changed.

## Preregistration and qualification

The [frozen protocol](PROTOCOL_WSD012.md) was committed before the
original read-only prediction run at base main
`0d3d5d1ca82889bdb7565187cb80e87f3dd347c0`.
The actual exact-checkout measurement ran at commit
`903bcc99a01bfa7a0b1a844db4ea3e1b44cfcf31` under CPython
3.11.18, hash seeds `0` and `123`, with no new training or tuning.

[**Original successful GitHub #49402599357**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49402599357):
both seeded subprocesses produced identical complete outputs. Raw
[seed-0](receipt_WSD012_seed0.json) and
[seed-123](receipt_WSD012_seed123.json) JSON receipts each preserve
all **56 original public focus predictions**, abstentions, source
text hashes, exact Unicode/codepoint and UTF-8 byte positions,
source-family evidence, candidate scores and negative outcomes.
The independent [auditor](audit.py) validates every row and
source Git identity and rejects tampered raw predictions.

The exact original prior-public BENCH046 dataset Git blob is
`b9c96cd03bb62bb39bfebcc0175d7f2f40ac361f`
(SHA256 `b04f1cd46d093b477fd011eb671a17fc2a082790514bac9c41380ba4299a4794`).
The original already reviewed WSD010 cue-rule Git blob is
`332f1a6a5b7baab97dc0df3d71d65db1d531dc88`
(SHA256 `e228e7d6cba224b42b19eac40b580f6c3a6ba3d2603dd8bb7aa3c6fbef9c0778`).
The complete fixed 56-row prediction SHA256 is
`1295006c0433184f2e9de6592c8bd712d06ed414a0fe953d371ddea654ea7f3c`
for **both** seeds.

## Complete observed public transfer outcome

The existing WSD010 cues directly declare only four focus surfaces:
`bilade`, `nyckeln`, `handduken`, `fil`. Exactly **14/56**
cases have those exact forms, while **42/56** have no original
reviewed WSD010 cue inventory. The 42 remain in the full denominator
and **all abstain**; they were not dropped, relabeled, or assigned
surface-inferred senses.

| Metric, original unmodified public task | Always abstain | Original WSD010 |
| --- | ---: | ---: |
| All 56 exact correct, including abstentions | **10/56 (17.9%)** | **19/56 (33.9%)** |
| Correct among 46 answerable | 0/46 | **9/46 (19.6%)** |
| Answerable selected coverage | 0% | **9/46 (19.6%)** |
| Selected correctness | Undefined | 9/9 (100%, highly selected) |
| All 10 underdetermined abstention controls | **10/10** | **10/10** |
| Whole contrast groups completely correct | 0/18 | **2/18** |
| WSD010-supported subset (14 cases) | 3/14 | **12/14 (85.7%)** |
| Supported answerable coverage | 0/11 | **9/11** |
| Unsupported subset (42 cases) | **7/42** | **7/42**, all abstained |

The all-56 numerator improves over abstain-all but should not be
misread as a trained-language-model gain. The supported-only result
on 14 public cases is unstable and strongly selected, and the 42
unreviewed focus forms dominate the full-denominator gap.

### Every negative supported outcome

Two previously published answerable BENCH046 cases did **not** receive
a sense (both due to `low_support` under original two-source-family
WSD001 thresholds):

- `sv-fil-01`: digital-file interpretation, only reviewed `upload`
  evidence family matched at the exact original occurrence.
- `sv-handduk-01`: idiomatic giving-up meaning, only reviewed
  `consequence` evidence family matched.

Both were correctly **abstentions**, not unsafe guesses; however,
they are **errors on answerable gold cases**, and neither was
removed from denominator nor used to adjust the rule inventory.

No wrong selected meaning occurred among the nine selected
answerable cases of this fixed task, but **9/9** is far too small
for an independent real-world selective precision claim.

## Experimental and rights limitations

BENCH046 cases were **already public and visible during WSD010
development**, and both BENCH046 and WSD010 fixtures have
provisional first-party editorial labels. This experiment is a
**nonblind, prior-public stress check**. It is not an
author-independent, publisher-adjudicated or source-disjoint test
and does not prove that reviewed rules generalize to unseen natural
Swedish.

The WSD010 implementation and caller-reviewed rules were frozen
and source-pinned before the WSD012 transfer script was introduced,
but that fact alone does **not** eliminate possible public benchmark
exposure. No private question-bank material, external corpus,
pretrained/LLM classifier, model weights, new lexical relation,
automatic synonym expansion or speculative metaphor substitution
was used.

To address the remaining accuracy limitations, future studies need
a **rights-cleared, independently annotated** source with semantic
phenomena beyond four exact word forms, compound meaning vs
structure, gapped idioms, negation, pronouns, direct-only synonyms
and actual expressions. All answerable, unanswerable and unsupported
cases must be kept in the same full denominator. Any new cue
learning or domain-specific rules must be frozen before unseen
labels are revealed, and performance should include confidence
calibration, selective error and source/expression-disjoint splits.

**Engineering decision:** preserve WSD010 as explicit reviewed
evidence and WSD001 conservative abstention. Do not promote this
public transfer as a general semantic model, new default word-sense
selector, verified synonym engine or causal model/throughput gain.
