"""Six input-only feature views for EXP056; no labels in feature fit."""
from collections import Counter
from dataclasses import dataclass
import unicodedata

import numpy as np

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from tokenizer_engine.variant_retrieval import LexicalToken

VIEWS = ("bpe", "compound", "spelling", "sound", "semantic", "context")


@dataclass(frozen=True)
class Input:
    tokens: tuple[LexicalToken, ...]
    focus: int

    def __post_init__(self):
        if not self.tokens or not 0 <= self.focus < len(self.tokens):
            raise ValueError("invalid input focus")
        if any(type(t) is not LexicalToken or t.kind not in ("word", "literal")
               or not t.surface or any(c.isspace() for c in t.surface)
               for t in self.tokens):
            raise ValueError("invalid typed input")


def normalize(token):
    return token.surface if token.kind == "literal" else unicodedata.normalize("NFC", token.surface.casefold())


def _merge(sequence, pair):
    out = []
    pos = 0
    while pos < len(sequence):
        if pos + 1 < len(sequence) and (sequence[pos], sequence[pos+1]) == pair:
            out.append(sequence[pos] + sequence[pos+1])
            pos += 2
        else:
            out.append(sequence[pos])
            pos += 1
    return tuple(out)


class CharacterBPE:
    """Small deterministic word-local weighted BPE, not SentencePiece."""
    def __init__(self, words, budget=96):
        frequency = Counter(words)
        sequences = {word: tuple(word) for word in sorted(frequency)}
        merges = []
        for _ in range(budget):
            pairs = Counter()
            for word, seq in sequences.items():
                for pair in zip(seq, seq[1:]):
                    pairs[pair] += frequency[word]
            if not pairs:
                break
            chosen = min(pairs, key=lambda p: (-pairs[p], p))
            if pairs[chosen] < 2:
                break
            merges.append(chosen)
            sequences = {word: _merge(seq, chosen) for word, seq in sequences.items()}
        self.merges = tuple(merges)

    def encode(self, word):
        seq = tuple(word)
        for pair in self.merges:
            seq = _merge(seq, pair)
        if "".join(seq) != word:
            raise AssertionError("BPE lost original normalized form")
        return seq


class SixViewFeatures:
    """Fit BPE, exact root frequencies, and view vocabularies from TRAIN only."""
    def __init__(self, train: tuple[Input, ...], lexicon, cap=512):
        if not train:
            raise ValueError("empty train inputs")
        self.lexicon = lexicon
        words = [normalize(t) for item in train for t in item.tokens if t.kind == "word"]
        self.bpe = CharacterBPE(words)
        counts = Counter(w for w in words if 2 <= len(w) <= 128 and w.isalpha())
        self.root_frequencies = dict(counts)
        self.compounds = CompoundTokenizer(counts)
        df = {v: Counter() for v in VIEWS}
        for item in train:
            for v, features in self.raw(item).items():
                df[v].update(features)
        self.vocab = {v: {key: i for i, key in enumerate(sorted(
            df[v], key=lambda k: (-df[v][k], k))[:cap])} for v in VIEWS}
        # Zero-feature channels have a one-column all-zero placeholder.
        self.dims = tuple(max(1, len(self.vocab[v])) for v in VIEWS)

    def raw(self, item: Input):
        out = {v: set() for v in VIEWS}
        # Token-derived channels are bags; literal IDs are never normalized,
        # decomposed, given spelling keys or mapped to semantic neighbors.
        for token in item.tokens:
            w = normalize(token)
            if token.kind == "literal":
                out["bpe"].add("id:" + w)
                continue
            out["bpe"].update("sub:" + part for part in self.bpe.encode(w))
            if 2 <= len(w) <= 128 and w.isalpha():
                hypotheses = self.compounds.analyze(w, top_k=1)
                if hypotheses and hypotheses[0].status == "recognized":
                    for piece in hypotheses[0].pieces:
                        if piece.lexeme is not None:
                            out["compound"].add("root:" + piece.lexeme)
            for key in swedish_ascii_variant_keys(w):
                if key.channel in ("spelling", "ascii_digraph", "ascii_mark_loss"):
                    out["spelling"].add(key.channel + ":" + key.signature)
                elif key.channel in ("loose_sound", "initial_sound"):
                    out["sound"].add(key.channel + ":" + key.signature)
            for sense in self.lexicon.lookup(w):
                out["semantic"].add("sense:" + sense.sense_id)
                for link in self.lexicon.relations(sense.sense_id):
                    if link.kind in ("synonym", "related"):
                        out["semantic"].add("sense:" + link.target_id)
                        out["semantic"].add(link.kind + ":" + link.target_id)
        # Ordered context, excluding the focus itself, even when it is a
        # literal ID. Left window is indexed by distance from focus.
        def context_key(t):
            return ("id:" if t.kind == "literal" else "w:") + normalize(t)
        left = list(reversed(item.tokens[max(0, item.focus-3):item.focus]))
        right = list(item.tokens[item.focus+1:item.focus+4])
        for side, tokens in (("l", left), ("r", right)):
            keys = tuple(context_key(t) for t in tokens)
            for j, key in enumerate(keys, 1):
                out["context"].add(side + ":any:" + key)
                out["context"].add(side + str(j) + ":" + key)
            for a, b in zip(keys, keys[1:]):
                out["context"].add(side + ":pair:" + a + ">" + b)
        return out

    def transform(self, rows):
        arrays = [np.zeros((len(rows), dim), dtype=np.float64) for dim in self.dims]
        for i, item in enumerate(rows):
            features = self.raw(item)
            for j, v in enumerate(VIEWS):
                known = sorted(self.vocab[v][f] for f in features[v] if f in self.vocab[v])
                if known:
                    arrays[j][i, known] = 1.0 / np.sqrt(len(known))
        return tuple(arrays)
