"""Opt-in missing-mark/digraph spelling evidence, never automatic identity."""
import re

from .spelling_variants import VariantKey
from .swedish_initial_sound import swedish_initial_sound_keys

_WORD = re.compile(r"[a-zåäö]{4,}")
_DIGRAPHS = (("å", "aa"), ("ä", "ae"), ("ö", "oe"))
_MARKS = (("å", "a"), ("ä", "a"), ("ö", "o"))


def _project(seed: VariantKey, channel: str, priority: int,
             replacements: tuple[tuple[str, str], ...]) -> VariantKey:
    word = seed.signature
    edits = list(seed.edits)
    for letter, replacement in replacements:
        if letter in word:
            word = word.replace(letter, replacement)
            edits.append(f"{channel}:{letter}_to_{replacement}")
    return VariantKey(channel, word, priority, tuple(edits))


def swedish_ascii_variant_keys(word: str) -> tuple[VariantKey, ...]:
    """Compose historical EXP052 evidence with two weaker ASCII hypotheses.

    Input is NFC/casefolded according to the caller's index policy. Mapping
    Swedish letters to ASCII here is neither a normative transliteration nor
    a semantic rule. Different words often share a signature. Only original
    alphabetic tokens of at least four characters qualify for the added keys;
    prior channels are returned untouched for every input.
    """
    prior = swedish_initial_sound_keys(word)
    if not _WORD.fullmatch(word):
        return prior
    seed = next(key for key in prior if key.channel == "spelling")
    return prior + (
        _project(seed, "ascii_digraph", 40, _DIGRAPHS),
        _project(seed, "ascii_mark_loss", 50, _MARKS),
    )
