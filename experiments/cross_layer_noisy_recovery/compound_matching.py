"""Pilot-only lexical matching; no gold annotations or learned parameters."""
from .baselines import best_match, words
from .compound_features import compound_evidence

def features(source, splitter, *, head_forms=None, mode="heads"):
    if mode not in ("heads", "components", "inflected_heads"):
        raise ValueError("unknown compound matching mode")
    result = words(source.text)
    for evidence in compound_evidence(source, splitter,
                                      head_forms=head_forms if mode == "inflected_heads" else None):
        # Do not expand ambiguous or potentially incomplete literal rankings.
        if evidence.whole_word_present or evidence.ranking_at_capacity:
            continue
        if evidence.inflections and evidence.alternatives:
            # Competing derivation families are not independent support.
            continue
        if len(evidence.alternatives) == 1:
            if mode == "components":
                result.update(evidence.alternatives[0])
            else:
                result.update(evidence.heads)
        if (mode == "inflected_heads" and not evidence.alternatives
                and len(evidence.inflections) == 1):
            result.add(evidence.inflections[0].lemma)
    return frozenset(result)

def predict_compound(source, labels, splitter, *, head_forms=None, mode="heads"):
    query = features(source, splitter, head_forms=head_forms, mode=mode)
    return best_match(query, labels)
