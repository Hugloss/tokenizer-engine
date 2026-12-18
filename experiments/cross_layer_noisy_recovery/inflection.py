"""Opt-in reviewed head forms; structural hypotheses, not semantic identity."""
from dataclasses import dataclass
import unicodedata
from types import MappingProxyType

def normalize(word):
    if type(word) is not str or not word:
        raise ValueError("expected alphabetic lexical form")
    normalized = unicodedata.normalize("NFC", word.lower())
    if not normalized.isalpha():
        raise ValueError("expected alphabetic lexical form")
    return normalized

@dataclass(frozen=True)
class HeadHypothesis:
    normalized_source: str
    proposed_word: str
    inflected_head: str
    lemma: str

class ReviewedHeadForms:
    def __init__(self, pairs):
        forms = {}
        for form, lemma in pairs:
            form, lemma = normalize(form), normalize(lemma)
            if form != lemma:
                forms.setdefault(form, set()).add(lemma)
        self.forms = MappingProxyType({k: tuple(sorted(v)) for k, v in forms.items()})

    def propose(self, word):
        word = normalize(word)
        result = set()
        for form, lemmas in self.forms.items():
            if len(word) > len(form) and word.endswith(form):
                prefix = word[:-len(form)]
                for lemma in lemmas:
                    result.add(HeadHypothesis(word, prefix + lemma, form, lemma))
        return tuple(sorted(result, key=lambda x: (x.proposed_word, x.inflected_head, x.lemma)))

def supported_hypotheses(word, forms, splitter):
    """Require a full compound analysis with the proposed lemma as final head."""
    result = []
    for hypothesis in forms.propose(word):
        if len(hypothesis.proposed_word) > splitter.max_word_length:
            continue
        analyses = splitter.analyze(hypothesis.proposed_word, top_k=16)
        if any(a.is_compound and a.pieces[-1].lexeme == hypothesis.lemma
               and a.pieces[-1].surface == hypothesis.lemma for a in analyses):
            result.append(hypothesis)
    return tuple(result)
