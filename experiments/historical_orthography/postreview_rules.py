"""Independent scoring controls for the authored rule diagnostic."""
import unittest
from benchmark_rules import POSITIVE, NEGATIVE, LEXICON, candidates


def score(fn):
    hits = total = ambiguous = false_inputs = 0
    for language, word, target in POSITIVE:
        found = fn(language, word)
        hits += target in found
        total += len(found)
        ambiguous += len(found) > 1
    for language, word in NEGATIVE:
        found = fn(language, word)
        total += len(found)
        false_inputs += bool(found)
    return dict(hits=hits, candidates=total, ambiguous=ambiguous,
                negative_false_inputs=false_inputs)


def gate(vocabulary):
    def lookup(language, word):
        words = vocabulary.get(language, set())
        return set() if word in words else candidates(language, word) & words
    return lookup


def scenarios():
    incomplete = {lang: set(words) for lang, words in LEXICON.items()}
    incomplete["sv"].remove("fara")
    missing_target = {lang: set(words) for lang, words in LEXICON.items()}
    missing_target["nb"].remove("gård")
    return {"raw": score(candidates), "oracle": score(gate(LEXICON)),
            "missing_modern_source": score(gate(incomplete)),
            "missing_target": score(gate(missing_target))}


class ReviewTests(unittest.TestCase):
    def test_raw(self):
        self.assertEqual(scenarios()["raw"], dict(hits=7, candidates=14,
                         ambiguous=1, negative_false_inputs=6))

    def test_oracle(self):
        self.assertEqual(scenarios()["oracle"], dict(hits=7, candidates=7,
                         ambiguous=0, negative_false_inputs=0))

    def test_missing_source(self):
        self.assertEqual(scenarios()["missing_modern_source"]["negative_false_inputs"], 1)

    def test_missing_target(self):
        self.assertEqual(scenarios()["missing_target"]["hits"], 6)


if __name__ == "__main__":
    import json
    print(json.dumps(scenarios(), indent=2))
    unittest.main()
