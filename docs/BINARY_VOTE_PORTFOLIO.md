# Binary vote portfolios — source-neutral, explicit and label-blind

`tokenizer_engine.binary_vote_portfolio` combines **three already
produced Boolean decisions**, exposes all original source evidence,
and makes abstention explicit. It does **not** load a trained model,
infer word meanings, choose an independent lexical source, score
gold labels, decide whether two models are independent, or change
the WSD001/WSD014 default.

## Public reusable API

```python
from tokenizer_engine.binary_vote_portfolio import (
    BinaryVote, prepare_binary_votes,
)

roles = ("train_model_a", "train_model_b", "reviewed_blend")
prepared = prepare_binary_votes(
    "public-source-case-001",
    (
        BinaryVote("reviewed_blend", True),
        BinaryVote("train_model_b", False),
        BinaryVote("train_model_a", True),
    ),
    roles=roles,
)

# Explicit public original role order; input generator was consumed once.
assert prepared.model_ids == roles
assert len(prepared.source_sha256) == 64
assert [v.predicted_true for v in prepared.original_votes] == [
    True, False, True,
]

majority = prepared.decide("majority")
assert majority.decision is True
assert majority.true_votes == 2

# Do not hide disagreement behind a forced meaning.
unanimous = prepared.decide("unanimous")
assert unanimous.decision is None
assert unanimous.reason == "disagreement"
assert unanimous.abstained

# Every downstream consumer can retain the original evidence/identity.
assert majority.original_votes == prepared.original_votes
assert majority.source_sha256 == prepared.source_sha256
```

All inputs are caller-supplied; use the **same exact role
identities** for a repeated source cohort. The helper sorts votes
into the explicitly declared role order, validates that every
role has exactly one source vote, and rejects duplicate or
unknown providers, malformed names, Boolean-like numeric values,
invalid Unicode case identifiers and inconsistent policy IDs.
`None` is never silently converted to `False`: **if any
source vote abstains, all fixed portfolios abstain** rather than
concealing incomplete evidence as an apparent majority.

## Exact policy semantics

The generic first/second/third roles have these fixed policies:

| Policy | Output, given three valid Boolean votes |
| --- | --- |
| `first_vote`, `second_vote`, `third_vote` | One explicit original source |
| `any_true` | True if at least one source predicts true |
| `all_true` | True only if all three predict true |
| `majority` | True if at least two predict true |
| `unanimous` | First vote if all three agree, otherwise abstain |
| `first_second_agreement` | First vote if first and second agree, otherwise abstain |

Every `PreparedBinaryVotes`, `BinaryVote` and
`PortfolioDecision` is an immutable, pickle-compatible
dataclass. The source fingerprint is derived from the exact
original UTF-8 case ID, model roles and Boolean/null votes,
not a mutable or global cache. There is deliberately **no
`gold_same`, `accuracy`, `confidence` or `probability`
field in the inference API**.

A portfolio cannot add independent semantic knowledge simply
because three model names are present. Three methods trained
on similar features may share errors, and a blend may be
mathematically derived from the other two scores.

## Evidence from real Swedish SweWiC WSD018

The [WSD018 preregistered study](../experiments/swewic_binary_portfolio/PROTOCOL_WSD018.md)
ran eight fixed source-neutral policies on original publisher
SweWiC 2.0 *binary same/different usage* decisions from WSD014.
The original publisher sentences were never copied to this
repository. Model votes and original Boolean labels were
already archived in the source-bound WSD014 experiment,
and no new model was fitted or benchmark threshold altered.

Development-only admission rejected every full-coverage
alternative. On 999 previously observed clean test cases,
the WSD014 `char_idf` baseline remained **569/999**.
A positive union detected more same-sense pairs
(130/500 versus 109/500) but raised false positives
(62 versus 39), losing net correctness (567/999).
Unanimity selected 906/999 but achieved only
509/906 = 56.18% selected accuracy, below the
full-coverage reference. The blended model's fixed common
threshold also makes its vote exactly equal to the majority
of the three Boolean methods, so it provides **no
independent third voting source**.

Read [complete negative and positive results](../experiments/swewic_binary_portfolio/RESULTS_WSD018.md),
[full original seed-0 archive](../experiments/swewic_binary_portfolio/original_WSD015_seed0.json.xz.b64),
[seed-123 archive](../experiments/swewic_binary_portfolio/original_WSD015_seed123.json.xz.b64),
[lossless source metadata receipts](../experiments/swewic_binary_portfolio/original_manifest_WSD015_seed0.json)
and [independent source/score auditor](../experiments/swewic_binary_portfolio/audit.py).

**Do not interpret these post-existing-test comparisons as
prospective generalization, calibrated uncertainty or a safe
semantic rewrite engine.** SweWiC labels had already been
examined by earlier WSD researchers. No claim follows about
unseen compounds, metaphors, idioms, synonyms, inferred senses,
production model decoding, vLLM throughput or peak RSS.

## Source identity amendment

The original source-frozen Boolean portfolio was first measured under
historical WSD015 before a separately implemented WSD015 recall-guard
study was merged. Its canonical name is now **WSD018**, recorded in
[AMENDMENT_WSD018_01.md](../experiments/swewic_binary_portfolio/AMENDMENT_WSD018_01.md).
Original LZMA/base64 source bytes, case IDs, Boolean decisions and
negative evaluations were not changed during renumbering.
