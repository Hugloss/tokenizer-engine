"""Independent executable oracle for SEM004 component overlap."""
from itertools import product
from compound_features import component_features


def main():
    sequences = [s for n in range(5) for s in product(('fordon', 'reparation', 'lager'), repeat=n)]
    checked = 0
    for p, h in product(sequences, repeat=2):
        remaining = list(h)
        shared = 0
        for token in p:
            if token in remaining:
                remaining.remove(token)
                shared += 1
        union = len(p) + len(remaining)
        expected = (shared / len(p) if p else 0.0,
                    shared / len(h) if h else 0.0,
                    shared / union if union else 0.0)
        actual = component_features(p, h)
        if actual != expected:
            raise AssertionError((p, h, expected, actual))
        checked += 1
    print(f'{checked} comparisons passed')


if __name__ == '__main__':
    main()
