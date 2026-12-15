"""WSD014: train-only character n-gram context similarity for Swedish WiC.

No publisher text, gold labels, sense IDs, or test data enter learned IDF.
This is a fixed exploratory binary same/different usage scorer, not an
automatic Swedish word-sense or compound/metaphor interpretation model.
"""

from collections import Counter
import hashlib
import json
import math
from types import MappingProxyType
from typing import Mapping

from experiments.swewic_evaluation.source_preflight import Focus, ReadSplit, WiCPair
from experiments.swewic_prediction.baselines import ContextFeatureCompiler

GRAM_SIZES = (3, 4, 5)
MAX_CONTEXT_WORD_LENGTH = 256
MAX_TRAIN_PAIRS = 100_000


def token_grams(token: str) -> Counter[str]:
    """Deterministic, bounded character 3/4/5-grams with whole-token edges."""
    if type(token) is not str or len(token) > MAX_CONTEXT_WORD_LENGTH:
        raise ValueError("invalid or overlong context word")
    try:
        token.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode token") from exc
    if not token:
        return Counter()
    framed = "^" + token + "$"
    result: Counter[str] = Counter()
    for size in GRAM_SIZES:
        for i in range(len(framed) - size + 1):
            result[framed[i:i + size]] += 1
    return result


class CharContextCompiler:
    """Prepared character context representations bound to a train-only IDF.

    Original source is indexed by the existing WSD006 ContextFeatureCompiler.
    Every once-derived immutable token/gram representation remains available
    to downstream users, not an implicit global cache or a model download.
    """

    def __init__(self, train: ReadSplit, word_compiler: ContextFeatureCompiler):
        if (not isinstance(train, ReadSplit) or train.name != "train" or
                not 1 <= train.size <= MAX_TRAIN_PAIRS or
                not isinstance(word_compiler, ContextFeatureCompiler) or
                word_compiler.train_source_sha256 != train.source_sha256):
            raise ValueError("character IDF must use matching original train only")
        self.train_source_sha256 = train.source_sha256
        self.word_compiler = word_compiler
        self.training_occurrences = 2 * train.size
        self._prepared: dict[tuple[str, int, int], Mapping[str, int]] = {}
        docfreq: Counter[str] = Counter()
        for item in train.cases:
            if not isinstance(item, WiCPair):
                raise TypeError("expected source-aligned WiC pair")
            for focus in (item.first, item.second):
                grams = self.grams_for(focus)
                docfreq.update(grams.keys())
        self.idf: Mapping[str, float] = MappingProxyType({
            key: math.log((1 + self.training_occurrences) / (1 + df)) + 1.
            for key, df in sorted(docfreq.items())
        })
        declaration = json.dumps(
            [self.train_source_sha256, GRAM_SIZES, MAX_CONTEXT_WORD_LENGTH,
             self.training_occurrences, sorted(docfreq.items())],
            ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        self.feature_inventory_sha256 = hashlib.sha256(declaration).hexdigest()

    @property
    def prepared_grams(self) -> Mapping[tuple[str, int, int], Mapping[str, int]]:
        return MappingProxyType(self._prepared)

    def grams_for(self, focus: Focus) -> Mapping[str, int]:
        if not isinstance(focus, Focus):
            raise TypeError("expected a publisher-aligned original focus")
        key = (focus.document.sha256, focus.mention.start, focus.mention.end)
        saved = self._prepared.get(key)
        if saved is not None:
            return saved
        # The existing source compiler has already excluded the exact focus
        # span, casefolded the observed words, and prepared bounded windows.
        context = self.word_compiler.context_features(focus)
        if (context.text_sha256 != focus.document.sha256 or
                (context.mention_start, context.mention_end) !=
                (focus.mention.start, focus.mention.end)):
            raise ValueError("stale or mismatched word context evidence")
        combined = Counter()
        for token in context.combined:
            combined.update(token_grams(token))
        frozen = MappingProxyType(dict(sorted(combined.items())))
        self._prepared[key] = frozen
        return frozen

    def similarity(self, first: Focus, second: Focus) -> float:
        """Symmetric, train-IDF cosine; unknown grams use train df=0."""
        a = self.grams_for(first)
        b = self.grams_for(second)
        if not a or not b:
            return 0.0
        default_idf = math.log(1 + self.training_occurrences) + 1.
        weights_a = {
            term: count * self.idf.get(term, default_idf)
            for term, count in a.items()
        }
        weights_b = {
            term: count * self.idf.get(term, default_idf)
            for term, count in b.items()
        }
        dot = sum(weights_a[term] * weights_b[term]
                  for term in sorted(weights_a.keys() & weights_b.keys()))
        n1 = math.sqrt(sum(w * w for w in weights_a.values()))
        n2 = math.sqrt(sum(w * w for w in weights_b.values()))
        if not n1 or not n2:
            return 0.0
        return max(0.0, min(1.0, dot / (n1 * n2)))

    def score_pair(self, pair: WiCPair) -> float:
        if not isinstance(pair, WiCPair):
            raise TypeError("expected source-aligned WiC pair")
        return self.similarity(pair.first, pair.second)
