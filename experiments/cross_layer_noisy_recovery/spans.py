"""Original codepoint spans shared by the authored pilot diagnostics."""
import unicodedata


def word_spans(text, *, punctuation=""):
    """Keep combining marks attached to the preceding alphanumeric token."""
    start = None
    for i, char in enumerate(text):
        if char.isalnum() or (start is not None and unicodedata.category(char).startswith("M")):
            if start is None:
                start = i
        else:
            if start is not None:
                yield start, i
                start = None
            if char in punctuation:
                yield i, i + 1
    if start is not None:
        yield start, len(text)


def cue_key(surface):
    """Normalize only the lookup key, preserving the original span."""
    return unicodedata.normalize("NFC", surface.casefold())
