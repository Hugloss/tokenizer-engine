"""Dependency-free nominal inference evaluation; no fitting or source access."""
from collections import Counter
from fractions import Fraction


def evaluate(gold, predicted, labels):
    gold, predicted, labels = tuple(gold), tuple(predicted), tuple(labels)
    if not gold or len(gold) != len(predicted):
        raise ValueError('nonempty aligned predictions required')
    if len(labels) < 2 or len(set(labels)) != len(labels):
        raise ValueError('distinct declared labels required')
    if any(x not in labels for x in gold + predicted):
        raise ValueError('unknown label')
    n = len(gold)
    errors = sum(a != b for a, b in zip(gold, predicted))
    counts = Counter(gold + predicted)
    total = 2 * n
    expected = Fraction(total * total - sum(v*v for v in counts.values()), total*(total-1))
    alpha = None if not expected else 1 - Fraction(errors, n)/expected
    return {'n': n, 'correct': n-errors, 'accuracy': Fraction(n-errors,n), 'alpha': alpha}


def paired(gold, baseline, challenger, labels):
    """Compare aligned predictions; positive net means more correct cases."""
    gold, baseline, challenger, labels = map(tuple, (gold, baseline, challenger, labels))
    before = evaluate(gold, baseline, labels)
    after = evaluate(gold, challenger, labels)
    counts = Counter((g == b, g == c) for g, b, c in zip(gold, baseline, challenger))
    return {'n': before['n'], 'both_correct': counts[True, True],
            'corrected': counts[False, True], 'regressed': counts[True, False],
            'both_wrong': counts[False, False],
            'net_correct': after['correct'] - before['correct']}
