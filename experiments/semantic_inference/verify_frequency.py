"""Independent executable oracle for SEM004 frequency overlap."""
from itertools import product
from frequency_features import frequency_features


def main():
    sequences = [s for n in range(5) for s in product(('bil', 'lager', 'fordon'), repeat=n)]
    checked = 0
    for p, h in product(sequences, repeat=2):
        remaining = list(h)
        shared = 0
        for token in p:
            if token in remaining:
                remaining.remove(token)
                shared += 1
        union = len(p) + len(remaining)
        expected = {'premise_frequency_coverage': shared / len(p) if p else 0.0,
                    'hypothesis_frequency_coverage': shared / len(h) if h else 0.0,
                    'frequency_jaccard': shared / union if union else 0.0}
        actual = frequency_features(' '.join(p) or '!', ' '.join(h) or '!')
        if actual != expected:
            raise AssertionError((p, h, expected, actual))
        checked += 1
    print(f'{checked} comparisons passed')


if __name__ == '__main__':
    main()
