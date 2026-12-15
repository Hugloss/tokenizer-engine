"""Opt-in initial-sound hypotheses; not a pronunciation or entity model."""
import re

from .spelling_variants import VariantKey, swedish_variant_keys

_WORD = re.compile(r"[a-zåäö]+")
# Longer prefixes before the context-sensitive single-letter alternatives.
_GROUPS = (
    ("SJ", re.compile(r"^(?:stj|skj|sch|sj|sk(?=[eiyäö]))")),
    ("TJ", re.compile(r"^(?:tj|kj|k(?=[eiyäö]))")),
    ("J", re.compile(r"^(?:dj|gj|hj|lj|j|g(?=[eiyäö]))")),
)


def swedish_initial_sound_keys(word: str) -> tuple[VariantKey, ...]:
    """Compose original EXP051 evidence with one weaker initial-sound key.

    Supply as the key_builder to SpellingVariantIndex. Input contract is the
    index's NFC/casefolded form. The source group is retained for audit. This
    deliberately leaves the rest of the word untouched; dialects, loans,
    stress, quantity and word-interior correspondences are not modeled.
    """
    prior = swedish_variant_keys(word)
    if len(word) < 3 or not _WORD.fullmatch(word):
        return prior
    for group, pattern in _GROUPS:
        match = pattern.match(word)
        if match and match.end() < len(word):
            # A reserved group marker prevents accidental equality between
            # different sound classes or concatenated grapheme sequences.
            suffix = word[match.end():]
            return prior + (VariantKey(
                "initial_sound", group + ":" + suffix, 30,
                (f"initial_{match.group()}_as_{group}",),
            ),)
    return prior
