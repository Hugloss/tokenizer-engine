"""EXP011: exact toy token-sequence vs decoded-byte probability accounting.

This is evaluation mathematics, not a trained LM, tokenizer or byte-native
causal decoder. External next-token callbacks can themselves be noncausal.
"""

from dataclasses import dataclass
import math
from typing import Callable, Mapping

from tokenizer_engine.utf8 import encode_utf8

LOG2 = math.log(2.0)


@dataclass(frozen=True)
class TokenPathScore:
    original_utf8_bytes: int
    emitted_tokens: int
    events_including_eos: int
    neg_log2_token_path: float
    token_path_bits_per_byte: float | None


@dataclass(frozen=True)
class ExactStringScore:
    original_utf8_bytes: int
    supported_tokenizations: int
    log_probability_bytes: float
    exact_neg_log2_bytes: float
    exact_bits_per_byte: float | None


def _contract(vocabulary: Mapping[int, bytes], eos: int) -> tuple[tuple[int, ...], dict[int, bytes]]:
    if not isinstance(vocabulary, Mapping) or not vocabulary:
        raise ValueError("a nonempty finite explicit token vocabulary is required")
    if type(eos) is not int or eos in vocabulary:
        raise ValueError("EOS must be a distinct integer token ID")
    pieces = {}
    for key, raw in vocabulary.items():
        if type(key) is not int or type(raw) is not bytes or not raw:
            raise ValueError("token IDs must be integers with nonempty byte pieces")
        pieces[key] = raw
    return tuple(sorted((*pieces, eos))), pieces


def _distribution(prefix: tuple[int, ...], predict: Callable,
                  expected_ids: tuple[int, ...]) -> dict[int, float]:
    result = predict(prefix)
    if not isinstance(result, Mapping) or set(result) != set(expected_ids):
        raise ValueError("model must return a complete next-token distribution including EOS")
    values = {}
    for token_id in expected_ids:
        value = result[token_id]
        if type(value) not in (int, float):
            raise ValueError("log probabilities must be real numbers")
        value = float(value)
        if math.isnan(value) or value == math.inf or value > 0:
            raise ValueError("invalid log probability")
        values[token_id] = value
    # Using full next-token normalization ensures path scores represent
    # actual probability mass, not arbitrary discriminative loss values.
    mass = math.fsum(math.exp(value) for value in values.values())
    if not math.isclose(mass, 1.0, rel_tol=1e-10, abs_tol=1e-12):
        raise ValueError("next-token log probabilities are not normalized")
    return values


def score_token_path(text: str, tokens: tuple[int, ...],
                     vocabulary: Mapping[int, bytes], eos: int,
                     predict: Callable[[tuple[int, ...]], Mapping[int, float]]) -> TokenPathScore:
    """Score exactly one chosen reversible path, including the EOS event."""
    expected, pieces = _contract(vocabulary, eos)
    if not isinstance(tokens, tuple) or any(type(t) is not int or t not in pieces for t in tokens):
        raise ValueError("tokenization must be an immutable tuple of known IDs")
    raw = bytes(encode_utf8(text).ids)
    if b"".join(pieces[t] for t in tokens) != raw:
        raise ValueError("token path is not a byte-exact reconstruction")
    total = 0.0
    prefix: tuple[int, ...] = ()
    for token_id in (*tokens, eos):
        probabilities = _distribution(prefix, predict, expected)
        total -= probabilities[token_id] / LOG2
        if token_id != eos:
            prefix += (token_id,)
    return TokenPathScore(len(raw), len(tokens), len(tokens) + 1,
                          total, total / len(raw) if raw else None)


def _logsumexp(values: list[float]) -> float:
    if not values:
        return -math.inf
    peak = max(values)
    if peak == -math.inf:
        return -math.inf
    return peak + math.log(math.fsum(math.exp(x - peak) for x in values))


def exact_byte_string_score(text: str, vocabulary: Mapping[int, bytes], eos: int,
                            predict: Callable[[tuple[int, ...]], Mapping[int, float]],
                            *, max_paths: int = 10_000,
                            max_bytes: int = 64) -> ExactStringScore:
    """Sum every complete tokenization path (plus EOS) for a *tiny* byte string.

    This is exponential in the general case. A bounded refusal is preferable
    to truncating and falsely calling an incomplete path sum 'exact'.
    """
    expected, pieces = _contract(vocabulary, eos)
    if type(max_paths) is not int or not 1 <= max_paths <= 1_000_000:
        raise ValueError("invalid path budget")
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1024:
        raise ValueError("invalid byte budget")
    raw = bytes(encode_utf8(text).ids)
    if len(raw) > max_bytes:
        raise ValueError("budget_exceeded: byte-string length")
    ranked = tuple(sorted(pieces.items()))
    logpaths: list[float] = []

    def visit(position: int, prefix: tuple[int, ...], path_logprob: float) -> None:
        if position == len(raw):
            if len(logpaths) >= max_paths:
                raise ValueError("budget_exceeded: number of tokenization paths")
            final = _distribution(prefix, predict, expected)
            logpaths.append(path_logprob + final[eos])
            return
        available = [(token_id, piece) for token_id, piece in ranked
                     if raw.startswith(piece, position)]
        if not available:
            return
        probs = _distribution(prefix, predict, expected)
        for token_id, piece in available:
            visit(position + len(piece), prefix + (token_id,),
                  path_logprob + probs[token_id])

    visit(0, (), 0.0)
    log_mass = _logsumexp(logpaths)
    nll = -log_mass / LOG2
    return ExactStringScore(len(raw), len(logpaths), log_mass, nll,
                            nll / len(raw) if raw else None)


def prefix_token_revisions(text: str, encode: Callable[[str], tuple[int, ...]],
                           vocabulary: Mapping[int, bytes], eos: int) -> dict[str, int]:
    """Count revisions of previously emitted token IDs across codepoint prefixes.

    Not a semantic or causal LM failure label: a tokenizer may defer decisions
    on partial words, and a token-level model can still be causal in its IDs.
    """
    _, pieces = _contract(vocabulary, eos)
    encode_utf8(text)
    previous: tuple[int, ...] = ()
    revisions = 0
    for i in range(len(text) + 1):
        part = text[:i]
        ids = encode(part)
        if not isinstance(ids, tuple) or any(type(t) is not int or t not in pieces for t in ids):
            raise ValueError("invalid prefix token IDs")
        if b"".join(pieces[t] for t in ids) != bytes(encode_utf8(part).ids):
            raise ValueError("prefix encoding is not byte-exact")
        if i and previous != ids[:len(previous)]:
            revisions += 1
        previous = ids
    return {"unicode_codepoint_prefix_steps": len(text),
            "previous_token_prefix_revisions": revisions}
