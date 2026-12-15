"""Small, source-neutral and label-blind three-vote binary decision portfolios.

This module consumes caller-owned Boolean predictions only; it does not
read model outputs, trained corpora, gold labels or private sources.
Combining correlated model decisions does NOT create independent evidence,
calibrated confidence or a better semantic predictor. Caller can inspect
exact source identities and every original vote, and explicitly choose
an opt-in policy without changing any prior trained model.
"""

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Iterable


POLICIES = frozenset((
    "first_vote", "second_vote", "third_vote",
    "any_true", "all_true", "majority",
    "unanimous", "first_second_agreement",
))
_MODEL_ID = re.compile(r"[a-z][a-z0-9_]{0,127}\Z", flags=re.ASCII)


def _case_id(value: str) -> str:
    if type(value) is not str or not value or value != value.strip():
        raise ValueError("case_id requires a nonempty exact string")
    try:
        raw = value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError("case_id contains invalid Unicode") from exc
    if len(raw) > 512 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError("case_id must be bounded and contain no control characters")
    return value


def _model_id(value: str) -> str:
    if type(value) is not str or _MODEL_ID.fullmatch(value) is None:
        raise ValueError("source model ID must be short ASCII snake_case")
    return value


@dataclass(frozen=True, slots=True)
class BinaryVote:
    """One explicit model/source vote; None is an ABSTENTION, not false."""

    model_id: str
    predicted_true: bool | None


@dataclass(frozen=True, slots=True)
class PortfolioDecision:
    """One fully auditable label-blind portfolio decision."""

    case_id: str
    policy: str
    decision: bool | None
    reason: str
    original_votes: tuple[BinaryVote, BinaryVote, BinaryVote]
    source_sha256: str
    true_votes: int
    false_votes: int

    @property
    def abstained(self) -> bool:
        return self.decision is None


@dataclass(frozen=True, slots=True)
class PreparedBinaryVotes:
    """Immutable original votes compiled once in caller-reviewed role order.

    `source_sha256` binds the opaque case ID, explicit three model IDs,
    and their exact true/false/null decisions. The method `decide(policy)`
    requires NO gold, contexts, labels, model inference or source rescans.
    """

    case_id: str
    original_votes: tuple[BinaryVote, BinaryVote, BinaryVote]
    source_sha256: str

    @property
    def model_ids(self) -> tuple[str, str, str]:
        a, b, c = self.original_votes
        return (a.model_id, b.model_id, c.model_id)

    def decide(self, policy: str) -> PortfolioDecision:
        if type(policy) is not str or policy not in POLICIES:
            raise ValueError("unknown or unreviewed decision portfolio policy")
        values = tuple(item.predicted_true for item in self.original_votes)
        true_count = sum(v is True for v in values)
        false_count = sum(v is False for v in values)

        # Missing input votes never silently become False, contribute an
        # implicit majority, or falsely claim reliable agreement.
        if any(value is None for value in values):
            chosen = None
            reason = "missing_source_vote"
        elif policy == "first_vote":
            chosen = values[0]
            reason = "selected_reference"
        elif policy == "second_vote":
            chosen = values[1]
            reason = "selected_reference"
        elif policy == "third_vote":
            chosen = values[2]
            reason = "selected_reference"
        elif policy == "any_true":
            chosen = true_count >= 1
            reason = "selected_union"
        elif policy == "all_true":
            chosen = true_count == 3
            reason = "selected_intersection"
        elif policy == "majority":
            chosen = true_count >= 2
            reason = "selected_majority"
        elif policy == "unanimous":
            chosen = values[0] if values[0] is values[1] is values[2] else None
            reason = "selected_agreement" if chosen is not None else "disagreement"
        else:
            assert policy == "first_second_agreement"
            chosen = values[0] if values[0] is values[1] else None
            reason = "selected_agreement" if chosen is not None else "disagreement"

        return PortfolioDecision(
            self.case_id, policy, chosen, reason, self.original_votes,
            self.source_sha256, true_count, false_count,
        )


def prepare_binary_votes(
    case_id: str,
    votes: Iterable[BinaryVote],
    *,
    roles: tuple[str, str, str],
) -> PreparedBinaryVotes:
    """Consume one iterable ONCE, check exactly three declared model roles.

    Input order is irrelevant; caller sets immutable first/second/third
    **semantic model role** ordering explicitly. One original source's
    decision must not be repeated under two different roles: the caller
    remains responsible for model/provider identity and independence.
    """
    _case_id(case_id)
    if type(roles) is not tuple or len(roles) != 3:
        raise ValueError("exactly three declared source model roles required")
    for role in roles:
        _model_id(role)
    if len(set(roles)) != 3:
        raise ValueError("model roles must have distinct IDs")
    if isinstance(votes, (str, bytes)) or not isinstance(votes, Iterable):
        raise TypeError("expected an iterable of typed BinaryVote objects")

    indexed: dict[str, BinaryVote] = {}
    seen = 0
    for vote in votes:
        seen += 1
        if seen > 3:
            raise ValueError("more than three source votes or duplicate input")
        if type(vote) is not BinaryVote:
            raise TypeError("all source votes must be BinaryVote objects")
        _model_id(vote.model_id)
        if vote.model_id not in roles or vote.model_id in indexed:
            raise ValueError("unknown/duplicated model source ID")
        if vote.predicted_true is not None and type(vote.predicted_true) is not bool:
            raise ValueError("source vote must be plain bool or None")
        indexed[vote.model_id] = vote
    if set(indexed) != set(roles):
        raise ValueError("all three original source decisions required")
    ordered = tuple(indexed[role] for role in roles)
    declaration = json.dumps(
        [case_id, [[x.model_id, x.predicted_true] for x in ordered]],
        ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8", "strict")
    return PreparedBinaryVotes(
        case_id, ordered, hashlib.sha256(declaration).hexdigest(),
    )
