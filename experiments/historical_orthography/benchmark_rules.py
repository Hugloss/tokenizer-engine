"""Authored diagnostic, not an authentic historical corpus."""
import unittest

# Frozen illustrative rules; not learned from the evaluation words.
RULES = {"sv": (("hv", "v"), ("fv", "v"), ("qv", "kv"), ("dt", "tt"), ("f", "v")),
         "nb": (("aa", "å"),), "da": (("aa", "å"),)}
TRAIN = (("sv", "hwad", "vad"), ("sv", "äfven", "även"),
         ("sv", "qvinna", "kvinna"), ("sv", "godt", "gott"),
         ("sv", "lif", "liv"), ("nb", "baat", "båt"))
POSITIVE = (("sv", "hvilken", "vilken"), ("sv", "öfver", "över"),
            ("sv", "qvarn", "kvarn"), ("sv", "rödt", "rött"),
            ("sv", "bref", "brev"), ("nb", "gaard", "gård"),
            ("nb", "haar", "hår"))
NEGATIVE = (("nb", "aaron"), ("nb", "aalto"), ("nb", "aachen"),
            ("sv", "fara"), ("sv", "fisk"), ("sv", "fint"),
            ("sv", "baat"), ("sv", "hus"))
# Deliberately small frozen lexicon, including competing valid modern forms.
LEXICON = {"sv": {"vilken", "över", "kvarn", "rött", "brev", "vara", "fara", "fisk", "fint", "hus"},
           "nb": {"gård", "hår", "båt"}}


def candidates(language, word):
    result = set()
    for old, new in RULES.get(language, ()):
        for i in range(len(word)):
            if word.startswith(old, i):
                result.add(word[:i] + new + word[i + len(old):])
    return result


def gated(language, word):
    if word in LEXICON.get(language, set()):
        return set()
    return candidates(language, word) & LEXICON.get(language, set())


def report():
    memorized = {(lang, old): {new} for lang, old, new in TRAIN}
    methods = {"exact": lambda lang, word: {word},
               "memorized": lambda lang, word: memorized.get((lang, word), set()),
               "rules": candidates, "lexicon_gated": gated}
    return {name: {
        "positive_recall": sum(target in fn(lang, word) for lang, word, target in POSITIVE),
        "negative_false_candidates": sum(bool(fn(lang, word) - {word}) for lang, word in NEGATIVE),
        "positive_total": len(POSITIVE), "negative_total": len(NEGATIVE)}
        for name, fn in methods.items()}


class Controls(unittest.TestCase):
    def test_disjoint(self):
        self.assertFalse({(l, w) for l, w, _ in TRAIN} & {(l, w) for l, w, _ in POSITIVE})

    def test_language_gate(self):
        self.assertEqual(candidates("sv", "baat"), set())

    def test_unsafe_rules(self):
        self.assertIn("åron", candidates("nb", "aaron"))
        self.assertIn("vara", candidates("sv", "fara"))
        self.assertEqual(gated("sv", "fara"), set())

    def test_report(self):
        result = report()
        self.assertEqual(result["memorized"]["positive_recall"], 0)
        self.assertEqual(result["rules"]["positive_recall"], len(POSITIVE))
        self.assertEqual(result["lexicon_gated"]["negative_false_candidates"], 0)


if __name__ == "__main__":
    import json
    print(json.dumps(report(), indent=2))
    unittest.main()
